"""Enforce workspace-owner and share-owner tenant integrity on PostgreSQL.

Revision ID: 0017_tenant_integrity_constraints
Revises: 0016_resource_member_shares

This migration intentionally refuses to repair or silently rewrite data. Run the
read-only tenant preflight against a restored staging copy first. PostgreSQL
constraints are installed only after existing rows satisfy the invariants.
Other dialects retain application-layer checks and emit an explicit skip notice.
"""
from alembic import op
import sqlalchemy as sa

revision = "0017_tenant_integrity_constraints"
down_revision = "0016_resource_member_shares"
branch_labels = None
depends_on = None

RESOURCE_TABLES = (
    "copilot_sessions",
    "knowledge_collections",
    "documents",
    "resumes",
)
SHARE_TABLES = (
    ("document_shares", "document_id", "documents"),
    ("resume_shares", "resume_id", "resumes"),
    ("session_member_shares", "session_id", "copilot_sessions"),
)


def upgrade():
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        print(
            "Skipping PostgreSQL tenant-integrity constraints: "
            "the current database dialect is " + bind.dialect.name
        )
        return

    inspector = sa.inspect(bind)
    required = {
        "workspace_memberships",
        "copilot_sessions",
        "knowledge_collections",
        "documents",
        "resumes",
        "document_shares",
        "resume_shares",
        "session_member_shares",
    }
    missing = sorted(table for table in required if not inspector.has_table(table))
    if missing:
        raise RuntimeError(
            "Cannot install tenant constraints; missing tables: " + ", ".join(missing)
        )

    membership_uniques = {
        tuple(item["column_names"])
        for item in inspector.get_unique_constraints("workspace_memberships")
    }
    if ("workspace_id", "user_id") not in membership_uniques:
        raise RuntimeError(
            "workspace_memberships must have UNIQUE(workspace_id, user_id)"
        )

    # Each resource owner must be a member of the workspace recorded on it.
    # Nullable workspace_id rows remain valid for legacy/unscoped resources.
    for table in RESOURCE_TABLES:
        columns = {item["name"] for item in inspector.get_columns(table)}
        if not {"id", "user_id", "workspace_id"}.issubset(columns):
            raise RuntimeError(
                f"Cannot enforce {table}: expected id, user_id and workspace_id columns"
            )
        unique_name = f"uq_{table}_id_user"
        fk_name = f"fk_{table}_workspace_owner_membership"
        existing_uniques = {
            tuple(item["column_names"])
            for item in inspector.get_unique_constraints(table)
        }
        if ("id", "user_id") not in existing_uniques:
            op.create_unique_constraint(unique_name, table, ["id", "user_id"])
        existing_fks = {item.get("name") for item in sa.inspect(bind).get_foreign_keys(table)}
        if fk_name not in existing_fks:
            op.create_foreign_key(
                fk_name,
                table,
                "workspace_memberships",
                ["workspace_id", "user_id"],
                ["workspace_id", "user_id"],
                ondelete="RESTRICT",
            )

    # A share's owner_user_id must be the actual owner of its referenced resource.
    for share_table, resource_column, resource_table in SHARE_TABLES:
        share_columns = {item["name"] for item in sa.inspect(bind).get_columns(share_table)}
        if not {resource_column, "owner_user_id"}.issubset(share_columns):
            raise RuntimeError(
                f"Cannot enforce {share_table}: expected {resource_column} and owner_user_id"
            )
        unique_name = f"uq_{resource_table}_id_user"
        existing_uniques = {
            tuple(item["column_names"])
            for item in sa.inspect(bind).get_unique_constraints(resource_table)
        }
        if ("id", "user_id") not in existing_uniques:
            op.create_unique_constraint(unique_name, resource_table, ["id", "user_id"])
        fk_name = f"fk_{share_table}_resource_owner"
        existing_fks = {item.get("name") for item in sa.inspect(bind).get_foreign_keys(share_table)}
        if fk_name not in existing_fks:
            op.create_foreign_key(
                fk_name,
                share_table,
                resource_table,
                [resource_column, "owner_user_id"],
                ["id", "user_id"],
                ondelete="CASCADE",
            )


def downgrade():
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        return

    for share_table, _, resource_table in reversed(SHARE_TABLES):
        fk_name = f"fk_{share_table}_resource_owner"
        existing_fks = {item.get("name") for item in sa.inspect(bind).get_foreign_keys(share_table)}
        if fk_name in existing_fks:
            op.drop_constraint(fk_name, share_table, type_="foreignkey")

    for table in reversed(RESOURCE_TABLES):
        fk_name = f"fk_{table}_workspace_owner_membership"
        existing_fks = {item.get("name") for item in sa.inspect(bind).get_foreign_keys(table)}
        if fk_name in existing_fks:
            op.drop_constraint(fk_name, table, type_="foreignkey")

    for table in reversed(RESOURCE_TABLES):
        unique_name = f"uq_{table}_id_user"
        existing_uniques = {item.get("name") for item in sa.inspect(bind).get_unique_constraints(table)}
        if unique_name in existing_uniques:
            op.drop_constraint(unique_name, table, type_="unique")
