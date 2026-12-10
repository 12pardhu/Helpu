"""Add team-shared documents, sessions, and durable collaboration events."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "0010_phase10_team_collaboration"
down_revision = "0009_phase10_billing_credits"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = inspect(bind)
    if not inspector.has_table("team_document_access"):
        op.create_table(
            "team_document_access",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("team_id", sa.Integer(), sa.ForeignKey("teams.id", ondelete="CASCADE"), nullable=False),
            sa.Column("document_id", sa.Integer(), sa.ForeignKey("documents.id", ondelete="CASCADE"), nullable=False),
            sa.Column("granted_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("created", sa.DateTime(), nullable=False),
            sa.UniqueConstraint("team_id", "document_id", name="uq_team_document_access"),
        )
        op.create_index("ix_team_document_access_team_id", "team_document_access", ["team_id"])
        op.create_index("ix_team_document_access_document_id", "team_document_access", ["document_id"])
    if not inspector.has_table("team_session_access"):
        op.create_table(
            "team_session_access",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("team_id", sa.Integer(), sa.ForeignKey("teams.id", ondelete="CASCADE"), nullable=False),
            sa.Column("session_id", sa.Integer(), sa.ForeignKey("copilot_sessions.id", ondelete="CASCADE"), nullable=False),
            sa.Column("granted_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("role", sa.String(20), nullable=False, server_default="viewer"),
            sa.Column("created", sa.DateTime(), nullable=False),
            sa.UniqueConstraint("team_id", "session_id", name="uq_team_session_access"),
        )
        op.create_index("ix_team_session_access_team_id", "team_session_access", ["team_id"])
        op.create_index("ix_team_session_access_session_id", "team_session_access", ["session_id"])
    if not inspector.has_table("team_session_events"):
        op.create_table(
            "team_session_events",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("team_id", sa.Integer(), sa.ForeignKey("teams.id", ondelete="CASCADE"), nullable=False),
            sa.Column("session_id", sa.Integer(), sa.ForeignKey("copilot_sessions.id", ondelete="CASCADE"), nullable=False),
            sa.Column("actor_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("event_type", sa.String(30), nullable=False),
            sa.Column("payload", sa.Text(), nullable=False),
            sa.Column("created", sa.DateTime(), nullable=False),
        )
        op.create_index("ix_team_session_events_team_session", "team_session_events", ["team_id", "session_id", "id"])


def downgrade():
    bind = op.get_bind()
    inspector = inspect(bind)
    if inspector.has_table("team_session_events"):
        op.drop_index("ix_team_session_events_team_session", table_name="team_session_events")
        op.drop_table("team_session_events")
    if inspector.has_table("team_session_access"):
        op.drop_index("ix_team_session_access_session_id", table_name="team_session_access")
        op.drop_index("ix_team_session_access_team_id", table_name="team_session_access")
        op.drop_table("team_session_access")
    if inspector.has_table("team_document_access"):
        op.drop_index("ix_team_document_access_document_id", table_name="team_document_access")
        op.drop_index("ix_team_document_access_team_id", table_name="team_document_access")
        op.drop_table("team_document_access")
