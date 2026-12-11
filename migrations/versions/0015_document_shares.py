"""Add explicit document sharing grants.

Revision ID: 0015_document_shares
Revises: 0014_workspace_audit
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "0015_document_shares"
down_revision = "0014_workspace_audit"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = inspect(bind)
    if not inspector.has_table("document_shares"):
        op.create_table(
            "document_shares",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("document_id", sa.Integer(), sa.ForeignKey("documents.id", ondelete="CASCADE"), nullable=False),
            sa.Column("owner_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("recipient_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("permission", sa.String(20), nullable=False, server_default="viewer"),
            sa.Column("revoked_at", sa.DateTime(), nullable=True),
            sa.Column("created", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.UniqueConstraint("document_id", "recipient_user_id", name="uq_document_share_recipient"),
        )
    indexes = {item["name"] for item in inspect(bind).get_indexes("document_shares")}
    for name, column in (
        ("ix_document_shares_document_id", "document_id"),
        ("ix_document_shares_owner_user_id", "owner_user_id"),
        ("ix_document_shares_recipient_user_id", "recipient_user_id"),
    ):
        if name not in indexes:
            op.create_index(name, "document_shares", [column])


def downgrade():
    bind = op.get_bind()
    if inspect(bind).has_table("document_shares"):
        indexes = {item["name"] for item in inspect(bind).get_indexes("document_shares")}
        for name in ("ix_document_shares_recipient_user_id", "ix_document_shares_owner_user_id", "ix_document_shares_document_id"):
            if name in indexes:
                op.drop_index(name, table_name="document_shares")
        op.drop_table("document_shares")
