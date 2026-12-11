"""Transaction-local PostgreSQL context used by future tenant RLS policies.

The principal is stored on the request-scoped SQLAlchemy Session. It is applied
both to the current transaction and to every later transaction opened by that
same Session (for example, after a route commits and then performs another
query). No RLS policies are enabled by this module.
"""
from sqlalchemy import event, text
from sqlalchemy.orm import Session


def _positive_id(value: int, field_name: str) -> str:
    """Accept only positive integer identities; reject bool and coercible strings."""
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{field_name} must be a positive integer")
    return str(value)


def _apply_context(connection, user_id: str, workspace_id: str) -> None:
    connection.execute(
        text("SELECT set_config('app.user_id', :user_id, true)"),
        {"user_id": user_id},
    )
    connection.execute(
        text("SELECT set_config('app.workspace_id', :workspace_id, true)"),
        {"workspace_id": workspace_id},
    )


@event.listens_for(Session, "after_begin")
def _restore_context_after_transaction_begin(session, transaction, connection):
    """Reapply context after commit/rollback when the Session starts a new txn."""
    context = session.info.get("nova_tenant_context")
    if context:
        _apply_context(connection, *context)


def set_tenant_context(
    session: Session,
    user_id: int,
    workspace_id: int | None = None,
) -> bool:
    """Bind an authenticated principal to this Session's PostgreSQL transactions."""
    if session.get_bind().dialect.name != "postgresql":
        return False

    context = (
        _positive_id(user_id, "user_id"),
        "" if workspace_id is None else _positive_id(workspace_id, "workspace_id"),
    )
    session.info["nova_tenant_context"] = context

    # Ensure the current transaction is covered as well. If this starts a new
    # transaction, the after_begin listener applies the settings exactly once.
    if session.in_transaction():
        connection = session.connection()
        _apply_context(connection, *context)
    else:
        session.connection()
    return True
