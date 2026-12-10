"""Add auditable pay-as-you-go credit ledger and Stripe webhook idempotency."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "0009_phase10_billing_credits"
down_revision = "0008_audio_usage_quotas"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = inspect(bind)
    if not inspector.has_table("credit_ledger"):
        op.create_table(
            "credit_ledger",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("team_id", sa.Integer(), sa.ForeignKey("teams.id", ondelete="CASCADE"), nullable=True),
            sa.Column("delta_seconds", sa.Integer(), nullable=False),
            sa.Column("entry_type", sa.String(40), nullable=False),
            sa.Column("idempotency_key", sa.String(180), nullable=False, unique=True),
            sa.Column("external_reference", sa.String(180), nullable=True),
            sa.Column("created", sa.DateTime(), nullable=False),
        )
        op.create_index("ix_credit_ledger_user_id", "credit_ledger", ["user_id"])
        op.create_index("ix_credit_ledger_team_id", "credit_ledger", ["team_id"])
        op.create_index("ix_credit_ledger_created", "credit_ledger", ["created"])
    if not inspector.has_table("payment_events"):
        op.create_table(
            "payment_events",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("provider", sa.String(30), nullable=False),
            sa.Column("event_id", sa.String(180), nullable=False, unique=True),
            sa.Column("payload_hash", sa.String(64), nullable=False),
            sa.Column("processed", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("created", sa.DateTime(), nullable=False),
        )
        op.create_index("ix_payment_events_event_id", "payment_events", ["event_id"])


def downgrade():
    bind = op.get_bind()
    inspector = inspect(bind)
    if inspector.has_table("payment_events"):
        op.drop_index("ix_payment_events_event_id", table_name="payment_events")
        op.drop_table("payment_events")
    if inspector.has_table("credit_ledger"):
        for name in ("ix_credit_ledger_created", "ix_credit_ledger_team_id", "ix_credit_ledger_user_id"):
            op.drop_index(name, table_name="credit_ledger")
        op.drop_table("credit_ledger")
