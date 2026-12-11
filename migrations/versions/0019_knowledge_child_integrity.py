"""Bind knowledge collections and document chunks to their resource owners.

Revision ID: 0019_knowledge_child_integrity
Revises: 0018_rls_ctx_helpers

This migration is deliberately fail-closed: it reports pre-existing owner
mismatches rather than rewriting content or silently changing ownership.
"""
from alembic import op
import sqlalchemy as sa

revision = "0019_knowledge_child_integrity"
down_revision = "0018_rls_ctx_helpers"
branch_labels = None
depends_on = None


def _constraint_names(bind, table, kind):
    inspector = sa.inspect(bind)
    if kind == "foreignkey":
        return {item.get("name") for item in inspector.get_foreign_keys(table)}
    if kind == "unique":
        return {item.get("name") for item in inspector.get_unique_constraints(table)}
    return set()


def upgrade():
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        print("Skipping PostgreSQL knowledge integrity constraints: " + bind.dialect.name)
        return

    inspector = sa.inspect(bind)
    required = {"documents", "document_chunks", "knowledge_collections"}
    missing = sorted(table for table in required if not inspector.has_table(table))
    if missing:
        raise RuntimeError("Cannot install knowledge constraints; missing tables: " + ", ".join(missing))

    for table in required:
        columns = {item["name"] for item in inspector.get_columns(table)}
        if table == "documents" and not {"id", "user_id", "collection_id"}.issubset(columns):
            raise RuntimeError("documents must contain id, user_id, and collection_id")
        if table == "document_chunks" and not {"document_id", "user_id"}.issubset(columns):
            raise RuntimeError("document_chunks must contain document_id and user_id")
        if table == "knowledge_collections" and not {"id", "user_id"}.issubset(columns):
            raise RuntimeError("knowledge_collections must contain id and user_id")

    # Do not install constraints over dirty data. These checks intentionally
    # fail the migration and leave remediation to a reviewed staging procedure.
    chunk_mismatch = bind.execute(sa.text("""
        SELECT c.id
        FROM document_chunks c
        JOIN documents d ON d.id = c.document_id
        WHERE c.user_id <> d.user_id
        LIMIT 1
    """)).first()
    if chunk_mismatch:
        raise RuntimeError(
            f"Cannot bind document chunks to their owner: mismatched chunk id {chunk_mismatch[0]}"
        )

    collection_mismatch = bind.execute(sa.text("""
        SELECT d.id
        FROM documents d
        LEFT JOIN knowledge_collections k
          ON k.id = d.collection_id AND k.user_id = d.user_id
        WHERE d.collection_id IS NOT NULL AND k.id IS NULL
        LIMIT 1
    """)).first()
    if collection_mismatch:
        raise RuntimeError(
            f"Cannot bind document collection to its owner: mismatched document id {collection_mismatch[0]}"
        )

    collection_uniques = {
        tuple(item["column_names"])
        for item in inspector.get_unique_constraints("knowledge_collections")
    }
    if ("id", "user_id") not in collection_uniques:
        if "uq_knowledge_collections_id_user" not in _constraint_names(bind, "knowledge_collections", "unique"):
            op.create_unique_constraint(
                "uq_knowledge_collections_id_user",
                "knowledge_collections",
                ["id", "user_id"],
            )

    # Documents can only reference a collection owned by the same user.
    # Deferred NO ACTION allows a user deletion to cascade through both parent
    # tables in one transaction; the collection-delete route first unlinks docs.
    if "fk_documents_collection_owner" not in _constraint_names(bind, "documents", "foreignkey"):
        op.create_foreign_key(
            "fk_documents_collection_owner",
            "documents",
            "knowledge_collections",
            ["collection_id", "user_id"],
            ["id", "user_id"],
            ondelete="NO ACTION",
            deferrable=True,
            initially="DEFERRED",
        )

    document_uniques = {
        tuple(item["column_names"])
        for item in inspector.get_unique_constraints("documents")
    }
    if ("id", "user_id") not in document_uniques:
        if "uq_documents_id_user" not in _constraint_names(bind, "documents", "unique"):
            op.create_unique_constraint("uq_documents_id_user", "documents", ["id", "user_id"])

    if "fk_document_chunks_document_owner" not in _constraint_names(bind, "document_chunks", "foreignkey"):
        op.create_foreign_key(
            "fk_document_chunks_document_owner",
            "document_chunks",
            "documents",
            ["document_id", "user_id"],
            ["id", "user_id"],
            ondelete="CASCADE",
        )


def downgrade():
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        return

    if "fk_document_chunks_document_owner" in _constraint_names(bind, "document_chunks", "foreignkey"):
        op.drop_constraint("fk_document_chunks_document_owner", "document_chunks", type_="foreignkey")
    if "fk_documents_collection_owner" in _constraint_names(bind, "documents", "foreignkey"):
        op.drop_constraint("fk_documents_collection_owner", "documents", type_="foreignkey")
    if "uq_documents_id_user" in _constraint_names(bind, "documents", "unique"):
        op.drop_constraint("uq_documents_id_user", "documents", type_="unique")
    if "uq_knowledge_collections_id_user" in _constraint_names(bind, "knowledge_collections", "unique"):
        op.drop_constraint("uq_knowledge_collections_id_user", "knowledge_collections", type_="unique")
