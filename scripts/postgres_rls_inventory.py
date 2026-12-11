"""Read-only PostgreSQL inventory for planning NOVA row-level security.

Usage:
    DATABASE_URL=postgresql+psycopg://... python scripts/postgres_rls_inventory.py

Reports public tables, partitioned tables, views, materialized views, foreign
tables, tenant-like columns, ownership, and RLS flags/policy counts. Makes no
schema or data changes.
"""
import os
import sys

from sqlalchemy import create_engine, text

RELATION_TYPES = {
    "r": "table",
    "p": "partitioned_table",
    "v": "view",
    "m": "materialized_view",
    "f": "foreign_table",
}
TENANT_COLUMNS = (
    "user_id",
    "owner_user_id",
    "workspace_id",
    "organization_id",
    "team_id",
)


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
        with engine.connect() as connection:
            rows = connection.execute(text("""
                SELECT c.relname,
                       c.relkind,
                       pg_get_userbyid(c.relowner) AS relation_owner,
                       c.relrowsecurity,
                       c.relforcerowsecurity,
                       COUNT(DISTINCT p.policyname) AS policy_count,
                       ARRAY_REMOVE(
                           ARRAY_AGG(DISTINCT a.attname)
                               FILTER (WHERE a.attname::text = ANY(:tenant_columns)),
                           NULL
                       ) AS tenant_columns
                FROM pg_class c
                JOIN pg_namespace n ON n.oid = c.relnamespace
                LEFT JOIN pg_attribute a
                  ON a.attrelid = c.oid
                 AND a.attnum > 0
                 AND NOT a.attisdropped
                LEFT JOIN pg_policies p
                  ON p.schemaname = n.nspname
                 AND p.tablename = c.relname
                WHERE n.nspname = 'public'
                  AND c.relkind::text = ANY(:relation_kinds)
                GROUP BY c.relname, c.relkind, c.relowner,
                         c.relrowsecurity, c.relforcerowsecurity
                ORDER BY c.relname
            """), {
                "tenant_columns": list(TENANT_COLUMNS),
                "relation_kinds": list(RELATION_TYPES),
            }).mappings().all()

        print("relation | type | owner | tenant-like columns | RLS enabled | FORCE RLS | policies")
        print("--- | --- | --- | --- | --- | --- | ---")
        for row in rows:
            tenant_columns = sorted(row["tenant_columns"] or [])
            print(
                f"{row['relname']} | {RELATION_TYPES[row['relkind']]} | "
                f"{row['relation_owner']} | {', '.join(tenant_columns) or '-'} | "
                f"{bool(row['relrowsecurity'])} | {bool(row['relforcerowsecurity'])} | "
                f"{int(row['policy_count'] or 0)}"
            )
        print(
            f"\nInventory complete: {len(rows)} public relations "
            "(tables, partitions, views, materialized views, foreign tables). "
            "No changes made."
        )
        return 0
    finally:
        engine.dispose()


if __name__ == "__main__":
    sys.exit(main())
