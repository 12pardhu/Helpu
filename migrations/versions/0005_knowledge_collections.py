"""Add account-scoped knowledge collections and document membership."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "0005_knowledge_collections"
down_revision = "0004_token_version"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = inspect(bind)
    if not inspector.has_table("knowledge_collections"):
        op.create_table(
            "knowledge_collections",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("name", sa.String(length=100), nullable=False),
            sa.Column("description", sa.String(length=300), nullable=False, server_default=""),
            sa.Column("created", sa.DateTime(), nullable=False),
            sa.Column("updated", sa.DateTime(), nullable=False),
        )
        op.create_index("ix_knowledge_collections_user_id", "knowledge_collections", ["user_id"])
    if "collection_id" not in {column["name"] for column in inspect(bind).get_columns("documents")}:
        op.add_column("documents", sa.Column("collection_id", sa.Integer(), sa.ForeignKey("knowledge_collections.id", ondelete="SET NULL"), nullable=True))
        op.create_index("ix_documents_collection_id", "documents", ["collection_id"])


def downgrade():
    bind = op.get_bind()
    inspector = inspect(bind)
    if inspector.has_table("documents") and "collection_id" in {column["name"] for column in inspector.get_columns("documents")}:
        op.drop_index("ix_documents_collection_id", table_name="documents")
        op.drop_column("documents", "collection_id")
    if inspector.has_table("knowledge_collections"):
        op.drop_index("ix_knowledge_collections_user_id", table_name="knowledge_collections")
        op.drop_table("knowledge_collections")
