"""Transaction-local PostgreSQL context used by future tenant RLS policies.

No policies are enabled by this module. Context is set only after application
authentication and is scoped to the current transaction to avoid connection-pool
identity leakage.
"""
from sqlalchemy import text
from sqlalchemy.orm import Session


def set_tenant_context(
    session: Session,
    user_id: int,
    workspace_id: int | None = None,
) -> bool:
    """Set authenticated principal context on PostgreSQL; return whether applied."""
    bind = session.get_bind()
    if bind.dialect.name != "postgresql":
        return False

    session.execute(
        text("SELECT set_config('app.user_id', :user_id, true)"),
        {"user_id": str(int(user_id))},
    )
    session.execute(
        text("SELECT set_config('app.workspace_id', :workspace_id, true)"),
        {"workspace_id": "" if workspace_id is None else str(int(workspace_id))},
    )
    return True
