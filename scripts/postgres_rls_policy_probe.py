"""Exercise owner RLS semantics under a restricted PostgreSQL role.

This is a disposable synthetic probe, not a migration for application tables.
It verifies that the installed context helper can be used in USING and WITH
CHECK policies and that missing/invalid context fails closed.
"""
import os
import sys

from sqlalchemy import create_engine, text
from sqlalchemy.exc import DBAPIError


def main() -> int:
    url = os.getenv("DATABASE_URL", "")
    if not url.startswith(("postgresql://", "postgresql+psycopg://")):
        print("ERROR: DATABASE_URL must point to disposable PostgreSQL; refusing to run.")
        return 2

    engine = create_engine(url, pool_pre_ping=True)
    try:
        with engine.begin() as connection:
            connection.execute(text("""
                DO $role$
                BEGIN
                    IF NOT EXISTS (
                        SELECT 1 FROM pg_catalog.pg_roles
                        WHERE rolname = 'nova_rls_probe_runtime'
                    ) THEN
                        CREATE ROLE nova_rls_probe_runtime NOLOGIN;
                    END IF;
                END
                $role$
            """))
            connection.execute(text("""
                CREATE TEMP TABLE nova_rls_probe (
                    id integer PRIMARY KEY,
                    user_id bigint NOT NULL,
                    payload text NOT NULL
                ) ON COMMIT DROP
            """))
            connection.execute(text("""
                INSERT INTO nova_rls_probe (id, user_id, payload)
                VALUES (1, 7, 'owner-seven'), (2, 8, 'owner-eight')
            """))
            connection.execute(text("ALTER TABLE nova_rls_probe ENABLE ROW LEVEL SECURITY"))
            connection.execute(text("ALTER TABLE nova_rls_probe FORCE ROW LEVEL SECURITY"))
            connection.execute(text("""
                CREATE POLICY nova_rls_probe_owner
                ON nova_rls_probe
                FOR ALL
                USING (user_id = public.nova_current_user_id())
                WITH CHECK (user_id = public.nova_current_user_id())
            """))
            connection.execute(text("""
                GRANT SELECT, INSERT, UPDATE, DELETE
                ON nova_rls_probe TO nova_rls_probe_runtime
            """))
            connection.execute(text("SET LOCAL ROLE nova_rls_probe_runtime"))

            connection.execute(text("SELECT set_config('app.user_id', '', true)"))
            rows = connection.execute(
                text("SELECT id FROM nova_rls_probe ORDER BY id")
            ).scalars().all()
            if rows:
                raise AssertionError(f"Missing context exposed rows: {rows!r}")

            connection.execute(text("SELECT set_config('app.user_id', 'malformed', true)"))
            rows = connection.execute(
                text("SELECT id FROM nova_rls_probe ORDER BY id")
            ).scalars().all()
            if rows:
                raise AssertionError(f"Malformed context exposed rows: {rows!r}")

            connection.execute(text("SELECT set_config('app.user_id', '7', true)"))
            rows = connection.execute(
                text("SELECT id FROM nova_rls_probe ORDER BY id")
            ).scalars().all()
            if rows != [1]:
                raise AssertionError(f"Owner policy returned unexpected rows: {rows!r}")

            connection.execute(text("""
                INSERT INTO nova_rls_probe (id, user_id, payload)
                VALUES (3, 7, 'new-owner-seven')
            """))

            try:
                with connection.begin_nested():
                    connection.execute(text("""
                        INSERT INTO nova_rls_probe (id, user_id, payload)
                        VALUES (4, 8, 'cross-tenant-insert')
                    """))
            except DBAPIError:
                pass
            else:
                raise AssertionError("WITH CHECK allowed a cross-tenant insert")

            try:
                with connection.begin_nested():
                    connection.execute(text("""
                        UPDATE nova_rls_probe SET user_id = 8 WHERE id = 1
                    """))
            except DBAPIError:
                pass
            else:
                raise AssertionError("WITH CHECK allowed ownership reassignment")

            connection.execute(text("RESET ROLE"))

        # The ON COMMIT DROP temp table is gone before its temporary test role
        # is removed, so the role has no remaining object grants.
        with engine.begin() as connection:
            connection.execute(text("DROP ROLE IF EXISTS nova_rls_probe_runtime"))
    finally:
        engine.dispose()

    print("PASS: restricted-role owner policy hides foreign rows and blocks cross-tenant writes.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
