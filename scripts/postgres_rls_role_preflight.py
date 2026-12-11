"""Read-only gate for the PostgreSQL role intended to run NOVA with RLS.

Usage:
    DATABASE_URL=postgresql+psycopg://... \
    NOVA_RLS_RUNTIME_ROLE=nova_app \
    python scripts/postgres_rls_role_preflight.py

This script makes no schema or data changes. It fails closed unless the connected
role is the expected runtime role, is neither superuser nor BYPASSRLS, does not
own protected tables, and all required tables have RLS enabled with policies.
"""
import os
import sys

from sqlalchemy import create_engine, text


REQUIRED_TABLES = (
    "copilot_sessions",
    "knowledge_collections",
    "documents",
    "resumes",
)


def main() -> int:
    url = os.getenv("DATABASE_URL", "")
    expected_role = os.getenv("NOVA_RLS_RUNTIME_ROLE", "").strip()
    if not url.startswith(("postgresql://", "postgresql+psycopg://")):
        print("FAIL: DATABASE_URL must point to PostgreSQL.")
        return 2
    if not expected_role:
        print("FAIL: NOVA_RLS_RUNTIME_ROLE must name the intended application role.")
        return 2

    engine = create_engine(url, pool_pre_ping=True)
    failures = []
    try:
        with engine.connect() as connection:
            role = connection.execute(text("""
                SELECT current_user AS role_name, r.rolsuper, r.rolbypassrls
                FROM pg_roles r
                WHERE r.rolname = current_user
            """)).mappings().one()

            print(f"Connected role: {role['role_name']}")
            if role["role_name"] != expected_role:
                failures.append("connected role does not match NOVA_RLS_RUNTIME_ROLE")
            if role["rolsuper"]:
                failures.append("runtime role is a PostgreSQL superuser")
            if role["rolbypassrls"]:
                failures.append("runtime role has BYPASSRLS")

            rows = connection.execute(text("""
                SELECT c.relname AS table_name,
                       pg_get_userbyid(c.relowner) AS table_owner,
                       c.relrowsecurity AS rls_enabled,
                       c.relforcerowsecurity AS force_rls,
                       COUNT(p.policyname) AS policy_count
                FROM pg_class c
                JOIN pg_namespace n ON n.oid = c.relnamespace
                LEFT JOIN pg_policies p
                  ON p.schemaname = n.nspname AND p.tablename = c.relname
                WHERE n.nspname = 'public'
                  AND c.relkind = 'r'
                  AND c.relname = ANY(:tables)
                GROUP BY c.relname, c.relowner, c.relrowsecurity, c.relforcerowsecurity
                ORDER BY c.relname
            """), {"tables": list(REQUIRED_TABLES)}).mappings().all()

            by_name = {row["table_name"]: row for row in rows}
            for table in REQUIRED_TABLES:
                row = by_name.get(table)
                if row is None:
                    failures.append(f"required table missing: {table}")
                    continue
                print(
                    f"{table}: owner={row['table_owner']}, "
                    f"rls={row['rls_enabled']}, force={row['force_rls']}, "
                    f"policies={row['policy_count']}"
                )
                if row["table_owner"] == role["role_name"] and not row["force_rls"]:
                    failures.append(f"runtime role owns {table} without FORCE ROW LEVEL SECURITY")
                if not row["rls_enabled"]:
                    failures.append(f"RLS is not enabled on {table}")
                if row["policy_count"] < 1:
                    failures.append(f"no RLS policy exists on {table}")

        if failures:
            print("NOT READY:")
            for failure in failures:
                print(f"- {failure}")
            return 1

        print("PASS: connected role is eligible for the inspected RLS-protected tables.")
        return 0
    finally:
        engine.dispose()


if __name__ == "__main__":
    sys.exit(main())
