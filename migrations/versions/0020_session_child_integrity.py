"""Bind meeting intelligence children to the owner of their parent session.

Revision ID: 0020_session_child_integrity
Revises: 0019_knowledge_child_integrity
"""
from alembic import op
import sqlalchemy as sa

revision = "0020_session_child_integrity"
down_revision = "0019_knowledge_child_integrity"
branch_labels = None
depends_on = None

CHILD_TABLES = ("meeting_insights", "meeting_action_items")


def _foreign_keys(bind, table):
    return {item.get("name") for item in sa.inspect(bind).get_foreign_keys(table)}


def upgrade():
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        print("Skipping PostgreSQL session-child integrity constraints: " + bind.dialect.name)
        return

    inspector = sa.inspect(bind)
    required = {"copilot_sessions", *CHILD_TABLES}
    missing = sorted(table for table in required if not inspector.has_table(table))
    if missing:
        raise RuntimeError("Cannot install session-child constraints; missing tables: " + ", ".join(missing))

    session_unique = {
        tuple(item["column_names"])
        for item in inspector.get_unique_constraints("copilot_sessions")
    }
    if ("id", "user_id") not in session_unique:
        raise RuntimeError("copilot_sessions must have UNIQUE(id, user_id) from tenant-integrity migration 0017")

    for table in CHILD_TABLES:
        columns = {item["name"] for item in inspector.get_columns(table)}
        if not {"id", "session_id", "user_id"}.issubset(columns):
            raise RuntimeError(f"{table} must contain id, session_id, and user_id")
        mismatch = bind.execute(sa.text(f"""
            SELECT child.id
            FROM {table} child
            JOIN copilot_sessions parent ON parent.id = child.session_id
            WHERE child.user_id <> parent.user_id
            LIMIT 1
        """)).first()
        if mismatch:
            raise RuntimeError(
                f"Cannot bind {table} to its session owner: mismatched row id {mismatch[0]}"
            )
        fk_name = f"fk_{table}_session_owner"
        if fk_name not in _foreign_keys(bind, table):
            op.create_foreign_key(
                fk_name,
                table,
                "copilot_sessions",
                ["session_id", "user_id"],
                ["id", "user_id"],
                ondelete="CASCADE",
            )


def downgrade():
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        return
    for table in reversed(CHILD_TABLES):
        fk_name = f"fk_{table}_session_owner"
        if fk_name in _foreign_keys(bind, table):
            op.drop_constraint(fk_name, table, type_="foreignkey")
