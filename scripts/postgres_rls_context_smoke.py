"""Verify NOVA PostgreSQL tenant context helpers against a disposable database.

Run after Alembic upgrade:
  DATABASE_URL=postgresql+psycopg://... python scripts/postgres_rls_context_smoke.py

No tables or application rows are modified. All settings are transaction-local.
"""
import os
import sys

from sqlalchemy import create_engine, text


def main() -> int:
    url = os.getenv("DATABASE_URL", "")
    if not url.startswith(("postgresql://", "postgresql+psycopg://")):
        print("ERROR: DATABASE_URL must point to PostgreSQL; refusing to run.")
        return 2

    engine = create_engine(url, pool_pre_ping=True)
    cases = [
        ("", None),
        ("abc", None),
        ("0", None),
        ("-7", None),
        ("999999999999999999999999999", None),
        ("42", 42),
    ]
    try:
        with engine.connect() as connection:
            with connection.begin():
                for raw, expected in cases:
                    connection.execute(
                        text("SELECT set_config('app.user_id', :value, true)"),
                        {"value": raw},
                    )
                    actual = connection.scalar(text("SELECT public.nova_current_user_id()"))
                    if actual != expected:
                        raise AssertionError(
                            f"user_id {raw!r}: expected {expected!r}, received {actual!r}"
                        )

                for raw, expected in cases:
                    connection.execute(
                        text("SELECT set_config('app.workspace_id', :value, true)"),
                        {"value": raw},
                    )
                    actual = connection.scalar(
                        text("SELECT public.nova_current_workspace_id()")
                    )
                    if actual != expected:
                        raise AssertionError(
                            f"workspace_id {raw!r}: expected {expected!r}, received {actual!r}"
                        )

            # A fresh transaction on the same connection must not inherit
            # transaction-local settings.
            user_id = connection.scalar(text("SELECT public.nova_current_user_id()"))
            workspace_id = connection.scalar(
                text("SELECT public.nova_current_workspace_id()")
            )
            if user_id not in (None, "") or workspace_id not in (None, ""):
                raise AssertionError("Transaction-local tenant context leaked")
    finally:
        engine.dispose()

    print("PASS: helper functions reject malformed identities and context does not leak.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
