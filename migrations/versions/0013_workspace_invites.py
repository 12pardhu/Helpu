"""Add pending workspace invitation lifecycle."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "0013_workspace_invites"
down_revision = "0012_nova_workspaces"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    if not inspect(bind).has_table("workspace_invites"):
        op.create_table(
            "workspace_invites",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("workspace_id", sa.Integer(), sa.ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False),
            sa.Column("invited_email", sa.String(320), nullable=False),
            sa.Column("role", sa.String(20), nullable=False, server_default="member"),
            sa.Column("token_hash", sa.String(64), nullable=False, unique=True),
            sa.Column("invited_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("expires", sa.DateTime(), nullable=False),
            sa.Column("accepted_at", sa.DateTime(), nullable=True),
            sa.Column("revoked_at", sa.DateTime(), nullable=True),
            sa.Column("created", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )
    indexes = {item["name"] for item in inspect(bind).get_indexes("workspace_invites")}
    for name, column in (
        ("ix_workspace_invites_workspace_id", "workspace_id"),
        ("ix_workspace_invites_invited_email", "invited_email"),
        ("ix_workspace_invites_token_hash", "token_hash"),
        ("ix_workspace_invites_invited_by_user_id", "invited_by_user_id"),
        ("ix_workspace_invites_expires", "expires"),
    ):
        if name not in indexes:
            op.create_index(name, "workspace_invites", [column], unique=(column == "token_hash"))


def downgrade():
    bind = op.get_bind()
    if inspect(bind).has_table("workspace_invites"):
        indexes = {item["name"] for item in inspect(bind).get_indexes("workspace_invites")}
        for name in (
            "ix_workspace_invites_expires",
            "ix_workspace_invites_invited_by_user_id",
            "ix_workspace_invites_token_hash",
            "ix_workspace_invites_invited_email",
            "ix_workspace_invites_workspace_id",
        ):
            if name in indexes:
                op.drop_index(name, table_name="workspace_invites")
        op.drop_table("workspace_invites")
