"""Add append-only team audit events for NOVA workspace governance."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "0011_nova_team_audit"
down_revision = "0010_phase10_team_collaboration"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = inspect(bind)
    if not inspector.has_table("team_audit_events"):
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
    existing_indexes = {item["name"] for item in inspect(bind).get_indexes("team_audit_events")}
    indexes = {
        "ix_team_audit_events_team_id": ["team_id"],
        "ix_team_audit_events_actor_user_id": ["actor_user_id"],
        "ix_team_audit_events_action": ["action"],
        "ix_team_audit_events_created": ["created"],
    }
    for name, columns in indexes.items():
        if name not in existing_indexes:
            op.create_index(name, "team_audit_events", columns)


def downgrade():
    bind = op.get_bind()
    inspector = inspect(bind)
    if not inspector.has_table("team_audit_events"):
        return
    existing_indexes = {item["name"] for item in inspector.get_indexes("team_audit_events")}
    for name in (
        "ix_team_audit_events_created",
        "ix_team_audit_events_action",
        "ix_team_audit_events_actor_user_id",
        "ix_team_audit_events_team_id",
    ):
        if name in existing_indexes:
            op.drop_index(name, table_name="team_audit_events")
    op.drop_table("team_audit_events")
