"""Exercise actual authentication-table operations through the restricted role.

Run only against a disposable PostgreSQL database. A temporary user is created
with the migration/primary connection and removed in a finally block.
"""
import hashlib
import os
import secrets
import sys
from datetime import datetime, timedelta, timezone

from sqlalchemy import create_engine, text
from sqlalchemy.exc import DBAPIError


FORBIDDEN = {
    "read billing plans": "SELECT * FROM public.user_plans LIMIT 0",
    "read organizations": "SELECT * FROM public.organizations LIMIT 0",
    "read workspaces": "SELECT * FROM public.workspaces LIMIT 0",
    "change account email": "UPDATE public.users SET email = email WHERE FALSE",
    "delete refresh tokens": "DELETE FROM public.refresh_tokens WHERE FALSE",
}


def main() -> int:
    primary_url = os.getenv("DATABASE_URL", "").strip()
    auth_url = os.getenv("NOVA_AUTH_DATABASE_URL", "").strip()
    expected_role = os.getenv("NOVA_AUTH_RUNTIME_ROLE", "").strip()
    if not primary_url.startswith(("postgresql://", "postgresql+psycopg://")):
        print("FAIL: DATABASE_URL must point to disposable PostgreSQL")
        return 2
    if not auth_url.startswith(("postgresql://", "postgresql+psycopg://")) or not expected_role:
        print("FAIL: set PostgreSQL NOVA_AUTH_DATABASE_URL and NOVA_AUTH_RUNTIME_ROLE")
        return 2

    primary = create_engine(primary_url, pool_pre_ping=True)
    auth = create_engine(auth_url, pool_pre_ping=True)
    user_id = None
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    email = f"nova-auth-probe-{secrets.token_hex(8)}@example.invalid"
    failures = []
    try:
        with primary.begin() as connection:
            user_id = connection.execute(
                text("""
                    INSERT INTO public.users
                        (email, name, password, token_version, created)
                    VALUES (:email, 'NOVA Auth Probe', 'probe-password-hash', 0, :created)
                    RETURNING id
                """),
                {"email": email, "created": now},
            ).scalar_one()

        with auth.begin() as connection:
            role = connection.execute(text("SELECT current_user")).scalar_one()
            if role != expected_role:
                failures.append(f"connected as {role!r}, expected {expected_role!r}")

            user = connection.execute(
                text("SELECT id, email, name, password, token_version, created "
                     "FROM public.users WHERE id = :user_id"),
                {"user_id": user_id},
            ).mappings().one()
            if user["email"] != email:
                failures.append("authentication user lookup returned unexpected account")

            refresh_hash = hashlib.sha256(secrets.token_bytes(32)).hexdigest()
            refresh_id = connection.execute(
                text("""
                    INSERT INTO public.refresh_tokens
                        (user_id, token_hash, expires, revoked, created)
                    VALUES (:user_id, :token_hash, :expires, 0, :created)
                    RETURNING id
                """),
                {"user_id": user_id, "token_hash": refresh_hash,
                 "expires": now + timedelta(days=30), "created": now},
            ).scalar_one()
            locked_refresh = connection.execute(
                text("SELECT id, user_id, token_hash, expires, revoked, created "
                     "FROM public.refresh_tokens WHERE token_hash = :token_hash FOR UPDATE"),
                {"token_hash": refresh_hash},
            ).mappings().one()
            if locked_refresh["id"] != refresh_id or locked_refresh["revoked"]:
                failures.append("refresh-token lookup/lock failed")
            connection.execute(
                text("UPDATE public.refresh_tokens SET revoked = 1 WHERE id = :id"),
                {"id": refresh_id},
            )
            replacement_hash = hashlib.sha256(secrets.token_bytes(32)).hexdigest()
            connection.execute(
                text("""
                    INSERT INTO public.refresh_tokens
                        (user_id, token_hash, expires, revoked, created)
                    VALUES (:user_id, :token_hash, :expires, 0, :created)
                """),
                {"user_id": user_id, "token_hash": replacement_hash,
                 "expires": now + timedelta(days=30), "created": now},
            )

            reset_hash = hashlib.sha256(secrets.token_bytes(32)).hexdigest()
            reset_id = connection.execute(
                text("""
                    INSERT INTO public.account_tokens
                        (user_id, purpose, token_hash, expires, used, created)
                    VALUES (:user_id, 'reset', :token_hash, :expires, 0, :created)
                    RETURNING id
                """),
                {"user_id": user_id, "token_hash": reset_hash,
                 "expires": now + timedelta(hours=1), "created": now},
            ).scalar_one()
            reset_row = connection.execute(
                text("SELECT id, user_id, purpose, token_hash, expires, used, created "
                     "FROM public.account_tokens WHERE token_hash = :token_hash AND used = 0 FOR UPDATE"),
                {"token_hash": reset_hash},
            ).mappings().one()
            if reset_row["id"] != reset_id:
                failures.append("account-token lookup/lock failed")
            connection.execute(
                text("UPDATE public.account_tokens SET used = 1 WHERE id = :id"),
                {"id": reset_id},
            )

            connection.execute(
                text("UPDATE public.users SET password = :password, token_version = token_version + 1 "
                     "WHERE id = :user_id"),
                {"password": "updated-probe-password-hash", "user_id": user_id},
            )
            email_row = connection.execute(
                text("SELECT id, user_id, verified, verified_at "
                     "FROM public.email_status WHERE user_id = :user_id"),
                {"user_id": user_id},
            ).first()
            if email_row is None:
                connection.execute(
                    text("INSERT INTO public.email_status (user_id, verified, verified_at) "
                         "VALUES (:user_id, 1, :verified_at)"),
                    {"user_id": user_id, "verified_at": now},
                )
            connection.execute(
                text("UPDATE public.email_status SET verified = 1, verified_at = :verified_at "
                     "WHERE user_id = :user_id"),
                {"verified_at": now, "user_id": user_id},
            )

        # Each forbidden statement must fail at the database privilege layer.
        with auth.connect() as connection:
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
        print("PASS: restricted role completed user lookup, refresh rotation,")
        print("      reset-token consumption, password update, and email verification.")
        print("PASS: billing, tenant-control, email mutation, and token deletion are denied.")
        return 0
    finally:
        if user_id is not None:
            with primary.begin() as connection:
                connection.execute(
                    text("DELETE FROM public.users WHERE id = :user_id"),
                    {"user_id": user_id},
                )
        auth.dispose()
        primary.dispose()


if __name__ == "__main__":
    sys.exit(main())
