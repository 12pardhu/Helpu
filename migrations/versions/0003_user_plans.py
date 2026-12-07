"""Add user subscription plan assignments."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "0003_user_plans"
down_revision = "0002_document_chunks"
branch_labels = None
depends_on = None

def upgrade():
    bind = op.get_bind()
    if not inspect(bind).has_table("user_plans"):
        op.create_table(
            "user_plans",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True),
            sa.Column("plan", sa.String(length=20), nullable=False, server_default="free"),
            sa.Column("status", sa.String(length=20), nullable=False, server_default="active"),
            sa.Column("created", sa.DateTime(), nullable=False),
            sa.Column("updated", sa.DateTime(), nullable=False),
        )
        op.create_index("ix_user_plans_user_id", "user_plans", ["user_id"])

def downgrade():
    bind = op.get_bind()
    if inspect(bind).has_table("user_plans"):
        op.drop_index("ix_user_plans_user_id", table_name="user_plans")
        op.drop_table("user_plans")
