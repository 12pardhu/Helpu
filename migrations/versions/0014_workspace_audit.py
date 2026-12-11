"""Add workspace audit history.

Revision ID: 0014_workspace_audit
Revises: 0013_workspace_invites
"""
from alembic import op
import sqlalchemy as sa

revision = "0014_workspace_audit"
down_revision = "0013_workspace_invites"
branch_labels = None
depends_on = None

def upgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if "workspace_audit_events" not in inspector.get_table_names():
        op.create_table(
            "workspace_audit_events",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("workspace_id", sa.Integer(), sa.ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False),
            sa.Column("actor_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("subject_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("action", sa.String(length=80), nullable=False),
            sa.Column("details_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created", sa.DateTime(), nullable=False),
        )
    inspector = sa.inspect(bind)
    indexes = {i["name"] for i in inspector.get_indexes("workspace_audit_events")}
    for name, column in [
        ("ix_workspace_audit_events_workspace_id", "workspace_id"),
        ("ix_workspace_audit_events_actor_user_id", "actor_user_id"),
        ("ix_workspace_audit_events_subject_user_id", "subject_user_id"),
        ("ix_workspace_audit_events_action", "action"),
        ("ix_workspace_audit_events_created", "created"),
    ]:
        if name not in indexes:
            op.create_index(name, "workspace_audit_events", [column])

def downgrade():
    op.drop_table("workspace_audit_events")
