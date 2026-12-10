"""Add structured meeting insights and trackable action items."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "0006_meeting_intelligence"
down_revision = "0005_knowledge_collections"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = inspect(bind)
    if not inspector.has_table("meeting_insights"):
        op.create_table(
            "meeting_insights",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("session_id", sa.Integer(), sa.ForeignKey("copilot_sessions.id", ondelete="CASCADE"), nullable=False, unique=True),
            sa.Column("transcript", sa.Text(), nullable=False),
            sa.Column("executive_summary", sa.Text(), nullable=False, server_default=""),
            sa.Column("key_points", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("decisions", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("risks", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("open_questions", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("follow_ups", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("updated", sa.DateTime(), nullable=False),
        )
        op.create_index("ix_meeting_insights_user_id", "meeting_insights", ["user_id"])
        op.create_index("ix_meeting_insights_session_id", "meeting_insights", ["session_id"])
    if not inspector.has_table("meeting_action_items"):
        op.create_table(
            "meeting_action_items",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("session_id", sa.Integer(), sa.ForeignKey("copilot_sessions.id", ondelete="CASCADE"), nullable=False),
            sa.Column("task", sa.Text(), nullable=False),
            sa.Column("owner", sa.String(length=160), nullable=False, server_default="Unassigned"),
            sa.Column("due_date", sa.String(length=80), nullable=False, server_default="Not specified"),
            sa.Column("status", sa.String(length=20), nullable=False, server_default="pending"),
            sa.Column("source_quote", sa.Text(), nullable=False, server_default=""),
            sa.Column("created", sa.DateTime(), nullable=False),
            sa.Column("updated", sa.DateTime(), nullable=False),
        )
        op.create_index("ix_meeting_action_items_user_id", "meeting_action_items", ["user_id"])
        op.create_index("ix_meeting_action_items_session_id", "meeting_action_items", ["session_id"])
        op.create_index("ix_meeting_action_items_status", "meeting_action_items", ["status"])


def downgrade():
    bind = op.get_bind()
    inspector = inspect(bind)
    if inspector.has_table("meeting_action_items"):
        for name in ("ix_meeting_action_items_status", "ix_meeting_action_items_session_id", "ix_meeting_action_items_user_id"):
            op.drop_index(name, table_name="meeting_action_items")
        op.drop_table("meeting_action_items")
    if inspector.has_table("meeting_insights"):
        for name in ("ix_meeting_insights_session_id", "ix_meeting_insights_user_id"):
            op.drop_index(name, table_name="meeting_insights")
        op.drop_table("meeting_insights")
