"""Add explicit member sharing for resumes and sessions.

Revision ID: 0016_resource_member_shares
Revises: 0015_document_shares
"""
from alembic import op
import sqlalchemy as sa

revision = "0016_resource_member_shares"
down_revision = "0015_document_shares"
branch_labels = None
depends_on = None


def _create_share_table(name, resource_column, unique_name):
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if not inspector.has_table(name):
        op.create_table(
            name,
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column(resource_column, sa.Integer(), nullable=False),
            sa.Column("owner_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("recipient_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("permission", sa.String(20), nullable=False, server_default="viewer"),
            sa.Column("revoked_at", sa.DateTime(), nullable=True),
            sa.Column("created", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.ForeignKeyConstraint([resource_column], [("resumes.id" if resource_column == "resume_id" else "copilot_sessions.id")], ondelete="CASCADE"),
            sa.UniqueConstraint(resource_column, "recipient_user_id", name=unique_name),
        )
    indexes = {item["name"] for item in sa.inspect(bind).get_indexes(name)}
    for column in (resource_column, "owner_user_id", "recipient_user_id"):
        index_name = f"ix_{name}_{column}"
        if index_name not in indexes:
            op.create_index(index_name, name, [column])


def upgrade():
    _create_share_table("resume_shares", "resume_id", "uq_resume_share_recipient")
    _create_share_table("session_member_shares", "session_id", "uq_session_member_share_recipient")


def downgrade():
    bind = op.get_bind()
    for name in ("session_member_shares", "resume_shares"):
        if sa.inspect(bind).has_table(name):
            indexes = {item["name"] for item in sa.inspect(bind).get_indexes(name)}
            for column in ("recipient_user_id", "owner_user_id", "session_id", "resume_id"):
                index_name = f"ix_{name}_{column}"
                if index_name in indexes:
                    op.drop_index(index_name, table_name=name)
            op.drop_table(name)
