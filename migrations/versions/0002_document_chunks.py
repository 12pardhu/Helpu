"""Add persisted document chunks and optional embeddings."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "0002_document_chunks"
down_revision = "0001_initial"
branch_labels = None
depends_on = None

def upgrade():
    bind = op.get_bind()
    if not inspect(bind).has_table("document_chunks"):
        op.create_table(
            "document_chunks",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("document_id", sa.Integer(), sa.ForeignKey("documents.id", ondelete="CASCADE"), nullable=False),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("filename", sa.String(length=255), nullable=False),
            sa.Column("chunk_index", sa.Integer(), nullable=False),
            sa.Column("content", sa.Text(), nullable=False),
            sa.Column("embedding", sa.Text(), nullable=True),
            sa.Column("created", sa.DateTime(), nullable=False),
        )
        op.create_index("ix_document_chunks_document_id", "document_chunks", ["document_id"])
        op.create_index("ix_document_chunks_user_id", "document_chunks", ["user_id"])

def downgrade():
    bind = op.get_bind()
    if inspect(bind).has_table("document_chunks"):
        op.drop_index("ix_document_chunks_user_id", table_name="document_chunks")
        op.drop_index("ix_document_chunks_document_id", table_name="document_chunks")
        op.drop_table("document_chunks")
