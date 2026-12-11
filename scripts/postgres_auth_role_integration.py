"""Exercise the pre-authentication role through a real PostgreSQL connection.

This is a disposable-CI/staging check. It performs no data mutations: permitted
updates use WHERE FALSE, while forbidden statements are expected to be rejected.
"""
import os
import sys

from sqlalchemy import create_engine, text
from sqlalchemy.exc import DBAPIError


ALLOWED_READS = ("users", "account_tokens", "refresh_tokens", "email_status")
FORBIDDEN = {
    "read billing plans": "SELECT * FROM public.user_plans LIMIT 0",
    "read organizations": "SELECT * FROM public.organizations LIMIT 0",
    "read workspaces": "SELECT * FROM public.workspaces LIMIT 0",
    "change account email": "UPDATE public.users SET email = email WHERE FALSE",
    "delete refresh tokens": "DELETE FROM public.refresh_tokens WHERE FALSE",
}


def main() -> int:
    url = os.getenv("NOVA_AUTH_DATABASE_URL", "").strip()
    expected_role = os.getenv("NOVA_AUTH_RUNTIME_ROLE", "").strip()
    if not url.startswith(("postgresql://", "postgresql+psycopg://")) or not expected_role:
        print("FAIL: set PostgreSQL NOVA_AUTH_DATABASE_URL and NOVA_AUTH_RUNTIME_ROLE")
        return 2

    engine = create_engine(url, pool_pre_ping=True)
    failures = []
    try:
        with engine.connect() as connection:
            role = connection.execute(text("SELECT current_user")).scalar_one()
            if role != expected_role:
                failures.append(f"connected as {role!r}, expected {expected_role!r}")

            for table in ALLOWED_READS:
                try:
                    connection.execute(text(f"SELECT * FROM public.{table} LIMIT 0"))
                except DBAPIError as exc:
                    connection.rollback()
                    failures.append(f"allowed read failed for {table}: {exc.__class__.__name__}")
                else:
                    connection.rollback()

            try:
                connection.execute(text(
                    "UPDATE public.users SET password = password, "
                    "token_version = token_version WHERE FALSE"
                ))
            except DBAPIError as exc:
                connection.rollback()
                failures.append(f"allowed credential-column update failed: {exc.__class__.__name__}")
            else:
                connection.rollback()

            for label, statement in FORBIDDEN.items():
                try:
                    connection.execute(text(statement))
                except DBAPIError:
                    connection.rollback()
                else:
                    connection.rollback()
                    failures.append(f"forbidden operation unexpectedly succeeded: {label}")

        if failures:
            print("FAIL: authentication role integration check")
            for failure in failures:
                print(f"- {failure}")
            return 1
        print("PASS: auth role can read its four auth tables and update credential columns only.")
        print("PASS: billing, tenant-control, email mutation, and token deletion are denied.")
        return 0
    finally:
        engine.dispose()


if __name__ == "__main__":
    sys.exit(main())
