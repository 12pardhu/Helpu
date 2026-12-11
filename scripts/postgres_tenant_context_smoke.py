"""Smoke-test PostgreSQL tenant context transaction and pool lifecycle.

Run only against a disposable PostgreSQL database:
    DATABASE_URL=postgresql+psycopg://... python scripts/postgres_tenant_context_smoke.py

The script changes no schema or application data. It uses synthetic identity values
only to verify transaction-local settings and connection reuse behavior.
"""
import os
import sys

from sqlalchemy import text

from helpu import SessionDB
from helpu_services.tenant_context import set_tenant_context


def main() -> int:
    database_url = os.getenv("DATABASE_URL", "")
    if not database_url.startswith(("postgresql://", "postgresql+psycopg://")):
        print("ERROR: DATABASE_URL must point to PostgreSQL; refusing to run.")
        return 2

    first = SessionDB()
    try:
        if not set_tenant_context(first, 987654321, 123456789):
            raise RuntimeError("PostgreSQL tenant context was not applied")

        current = first.execute(
            text("SELECT current_setting('app.user_id', true), current_setting('app.workspace_id', true)")
        ).one()
        if tuple(current) != ("987654321", "123456789"):
            raise RuntimeError(f"Unexpected initial context: {tuple(current)!r}")

        # A new transaction on the same Session must receive the principal again.
        first.commit()
        restored = first.execute(
            text("SELECT current_setting('app.user_id', true), current_setting('app.workspace_id', true)")
        ).one()
        if tuple(restored) != ("987654321", "123456789"):
            raise RuntimeError(f"Context was not restored after commit: {tuple(restored)!r}")
        first.rollback()
    finally:
        first.close()

    # A fresh Session must not inherit the prior request's identity from the pool.
    second = SessionDB()
    try:
        leaked = second.execute(
            text("SELECT current_setting('app.user_id', true), current_setting('app.workspace_id', true)")
        ).one()
        if tuple(leaked) not in ((None, None), ("", "")):
            raise RuntimeError(f"Tenant context leaked into a fresh Session: {tuple(leaked)!r}")
        second.rollback()
    finally:
        second.close()

    print("PASS: context applied, restored after commit, and absent in a fresh Session.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
