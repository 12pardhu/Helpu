"""Add server-side audio trial usage accounting."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "0008_audio_usage_quotas"
down_revision = "0007_phase9_product_features"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = inspect(bind)
    if not inspector.has_table("audio_usage_records"):
        op.create_table(
            "audio_usage_records",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("duration_seconds", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("created", sa.DateTime(), nullable=False),
        )
        op.create_index("ix_audio_usage_records_user_id", "audio_usage_records", ["user_id"])
        op.create_index("ix_audio_usage_records_created", "audio_usage_records", ["created"])


def downgrade():
    bind = op.get_bind()
    inspector = inspect(bind)
    if inspector.has_table("audio_usage_records"):
        op.drop_index("ix_audio_usage_records_created", table_name="audio_usage_records")
        op.drop_index("ix_audio_usage_records_user_id", table_name="audio_usage_records")
        op.drop_table("audio_usage_records")
