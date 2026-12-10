"""Add Phase 9 session sharing and team foundations."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "0007_phase9_product_features"
down_revision = "0006_meeting_intelligence"
branch_labels = None
depends_on = None

def upgrade():
    bind = op.get_bind()
    inspector = inspect(bind)
    if not inspector.has_table("session_shares"):
        op.create_table(
            "session_shares",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("session_id", sa.Integer(), sa.ForeignKey("copilot_sessions.id", ondelete="CASCADE"), nullable=False),
            sa.Column("owner_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("token_hash", sa.String(64), nullable=False, unique=True),
            sa.Column("expires", sa.DateTime(), nullable=False),
            sa.Column("revoked", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("created", sa.DateTime(), nullable=False),
        )
        op.create_index("ix_session_shares_session_id", "session_shares", ["session_id"])
        op.create_index("ix_session_shares_owner_user_id", "session_shares", ["owner_user_id"])
        op.create_index("ix_session_shares_token_hash", "session_shares", ["token_hash"])
        op.create_index("ix_session_shares_expires", "session_shares", ["expires"])
    if not inspector.has_table("teams"):
        op.create_table(
            "teams",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("owner_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("name", sa.String(120), nullable=False),
            sa.Column("created", sa.DateTime(), nullable=False),
        )
        op.create_index("ix_teams_owner_user_id", "teams", ["owner_user_id"])
    if not inspector.has_table("team_members"):
        op.create_table(
            "team_members",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("team_id", sa.Integer(), sa.ForeignKey("teams.id", ondelete="CASCADE"), nullable=False),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("role", sa.String(20), nullable=False, server_default="member"),
            sa.Column("status", sa.String(20), nullable=False, server_default="active"),
            sa.Column("created", sa.DateTime(), nullable=False),
        )
        op.create_index("ix_team_members_team_id", "team_members", ["team_id"])
        op.create_index("ix_team_members_user_id", "team_members", ["user_id"])
    if not inspector.has_table("team_invites"):
        op.create_table(
            "team_invites",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("team_id", sa.Integer(), sa.ForeignKey("teams.id", ondelete="CASCADE"), nullable=False),
            sa.Column("invited_email", sa.String(320), nullable=False),
            sa.Column("role", sa.String(20), nullable=False, server_default="member"),
            sa.Column("token_hash", sa.String(64), nullable=False, unique=True),
            sa.Column("expires", sa.DateTime(), nullable=False),
            sa.Column("accepted_at", sa.DateTime(), nullable=True),
            sa.Column("created", sa.DateTime(), nullable=False),
        )
        op.create_index("ix_team_invites_team_id", "team_invites", ["team_id"])
        op.create_index("ix_team_invites_invited_email", "team_invites", ["invited_email"])
        op.create_index("ix_team_invites_token_hash", "team_invites", ["token_hash"])
        op.create_index("ix_team_invites_expires", "team_invites", ["expires"])

def downgrade():
    bind = op.get_bind()
    inspector = inspect(bind)
    for table, indexes in (
        ("team_invites", ["ix_team_invites_expires", "ix_team_invites_token_hash", "ix_team_invites_invited_email", "ix_team_invites_team_id"]),
        ("team_members", ["ix_team_members_user_id", "ix_team_members_team_id"]),
        ("teams", ["ix_teams_owner_user_id"]),
        ("session_shares", ["ix_session_shares_expires", "ix_session_shares_token_hash", "ix_session_shares_owner_user_id", "ix_session_shares_session_id"]),
    ):
        if inspector.has_table(table):
            for index in indexes:
                op.drop_index(index, table_name=table)
            op.drop_table(table)
