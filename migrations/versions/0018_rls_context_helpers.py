"""Install fail-closed PostgreSQL tenant-context accessors.

These helpers only parse transaction-local settings. They do not grant access,
bypass RLS, query protected tables, or enable any row-level security policy.
"""
from alembic import op

revision = "0018_rls_context_helpers"
down_revision = "0017_tenant_integrity_constraints"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        print("Skipping PostgreSQL RLS context helpers: " + bind.dialect.name)
        return

    op.execute("""
        CREATE OR REPLACE FUNCTION public.nova_current_user_id()
        RETURNS bigint
        LANGUAGE sql
        STABLE
        PARALLEL SAFE
        AS $function$
            WITH raw_value AS (
                SELECT pg_catalog.current_setting('app.user_id', true) AS value
            )
            SELECT CASE
                WHEN value ~ '^[1-9][0-9]{0,18}$' THEN
                    CASE
                        WHEN value::numeric <= 9223372036854775807
                        THEN value::bigint
                    END
            END
            FROM raw_value
        $function$
    """)
    op.execute("""
        CREATE OR REPLACE FUNCTION public.nova_current_workspace_id()
        RETURNS bigint
        LANGUAGE sql
        STABLE
        PARALLEL SAFE
        AS $function$
            WITH raw_value AS (
                SELECT pg_catalog.current_setting('app.workspace_id', true) AS value
            )
            SELECT CASE
                WHEN value ~ '^[1-9][0-9]{0,18}$' THEN
                    CASE
                        WHEN value::numeric <= 9223372036854775807
                        THEN value::bigint
                    END
            END
            FROM raw_value
        $function$
    """)


def downgrade():
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        return
    op.execute("DROP FUNCTION IF EXISTS public.nova_current_workspace_id()")
    op.execute("DROP FUNCTION IF EXISTS public.nova_current_user_id()")
