"""Add append-only team audit events for NOVA workspace governance."""
from alembic import op
import sqlalchemy as sa

revision = "0011_nova_team_audit"
down_revision = "0010_phase10_team_collaboration"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "team_audit_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("team_id", sa.Integer(), sa.ForeignKey("teams.id", ondelete="CASCADE"), nullable=False),
        sa.Column("actor_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("action", sa.String(length=80), nullable=False),
        sa.Column("resource_type", sa.String(length=40), nullable=False),
        sa.Column("resource_id", sa.String(length=80), nullable=True),
        sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("created", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_team_audit_events_team_id", "team_audit_events", ["team_id"])
    op.create_index("ix_team_audit_events_actor_user_id", "team_audit_events", ["actor_user_id"])
    op.create_index("ix_team_audit_events_action", "team_audit_events", ["action"])
    op.create_index("ix_team_audit_events_created", "team_audit_events", ["created"])


def downgrade():
    op.drop_index("ix_team_audit_events_created", table_name="team_audit_events")
    op.drop_index("ix_team_audit_events_action", table_name="team_audit_events")
    op.drop_index("ix_team_audit_events_actor_user_id", table_name="team_audit_events")
    op.drop_index("ix_team_audit_events_team_id", table_name="team_audit_events")
    op.drop_table("team_audit_events")
