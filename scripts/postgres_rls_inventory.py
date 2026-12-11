"""Read-only PostgreSQL inventory for planning NOVA row-level security.

Usage:
    DATABASE_URL=postgresql+psycopg://... python scripts/postgres_rls_inventory.py

The script does not create policies or change schema/data. It reports public
tables, tenant-like columns, and existing RLS flags/policy counts.
"""
import os
import sys

from sqlalchemy import create_engine, inspect, text


def main() -> int:
    url = os.getenv("DATABASE_URL", "")
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql+psycopg://", 1)
    elif url.startswith("postgresql://"):
        url = url.replace("postgresql://", "postgresql+psycopg://", 1)
    if not url.startswith("postgresql+psycopg://"):
        print("ERROR: DATABASE_URL must use PostgreSQL/psycopg; refusing to run.")
        return 2

    engine = create_engine(url, pool_pre_ping=True)
    try:
        inspector = inspect(engine)
        tables = sorted(inspector.get_table_names(schema="public"))
        with engine.connect() as connection:
            catalog = connection.execute(text("""
                SELECT c.relname,
                       c.relrowsecurity,
                       c.relforcerowsecurity,
                       COUNT(p.policyname) AS policy_count
                FROM pg_class c
                JOIN pg_namespace n ON n.oid = c.relnamespace
                LEFT JOIN pg_policies p
                  ON p.schemaname = n.nspname AND p.tablename = c.relname
                WHERE n.nspname = 'public' AND c.relkind = 'r'
                GROUP BY c.relname, c.relrowsecurity, c.relforcerowsecurity
                ORDER BY c.relname
            """)).mappings()
            rls = {row["relname"]: row for row in catalog}

        print("table | tenant-like columns | RLS enabled | FORCE RLS | policies")
        print("--- | --- | --- | --- | ---")
        for table in tables:
            columns = {column["name"] for column in inspector.get_columns(table, schema="public")}
            tenant_columns = sorted(columns.intersection({"user_id", "owner_user_id", "workspace_id", "organization_id", "team_id"}))
            row = rls.get(table, {})
            print(
                f"{table} | {', '.join(tenant_columns) or '-'} | "
                f"{bool(row.get('relrowsecurity', False))} | "
                f"{bool(row.get('relforcerowsecurity', False))} | "
                f"{int(row.get('policy_count', 0) or 0)}"
            )
        print(f"\nInventory complete: {len(tables)} public tables. No changes made.")
        return 0
    finally:
        engine.dispose()


if __name__ == "__main__":
    sys.exit(main())
