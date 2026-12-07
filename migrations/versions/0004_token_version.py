"""Add user token version for access-token revocation."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "0004_token_version"
down_revision = "0003_user_plans"
branch_labels = None
depends_on = None

def upgrade():
    bind = op.get_bind()
    if "token_version" not in {col["name"] for col in inspect(bind).get_columns("users")}:
        op.add_column("users", sa.Column("token_version", sa.Integer(), nullable=False, server_default="0"))

def downgrade():
    bind = op.get_bind()
    if "token_version" in {col["name"] for col in inspect(bind).get_columns("users")}:
        op.drop_column("users", "token_version")
