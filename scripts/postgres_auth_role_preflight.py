"""Read-only preflight for a dedicated NOVA pre-authentication PostgreSQL role.

This does not create roles or grants and does not change application connection
wiring. Run only against a disposable/staging database before considering the
separate authentication connection rollout.
"""
import os
import sys

from sqlalchemy import create_engine, text


REQUIRED_TABLE_PRIVILEGES = {
    "account_tokens": ("SELECT", "INSERT", "UPDATE"),
    "refresh_tokens": ("SELECT", "INSERT", "UPDATE"),
    "email_status": ("SELECT", "UPDATE"),
}
REQUIRED_USER_COLUMN_SELECTS = ("id", "email", "name", "password", "token_version")
REQUIRED_USER_COLUMN_UPDATES = ("password", "token_version")


def main() -> int:
    url = os.getenv("DATABASE_URL", "")
    auth_role = os.getenv("NOVA_AUTH_RUNTIME_ROLE", "").strip()
    owner_role = os.getenv("NOVA_MIGRATION_ROLE", "").strip()
    if not url.startswith(("postgresql://", "postgresql+psycopg://")):
        print("FAIL: DATABASE_URL must point to PostgreSQL.")
        return 2
    if not auth_role or not owner_role or auth_role == owner_role:
        print("FAIL: set distinct NOVA_AUTH_RUNTIME_ROLE and NOVA_MIGRATION_ROLE values.")
        return 2

    engine = create_engine(url, pool_pre_ping=True)
    failures = []
    try:
        with engine.connect() as connection:
            roles = connection.execute(text("""
                SELECT rolname, rolsuper, rolbypassrls, rolcanlogin
                FROM pg_roles
                WHERE rolname = ANY(:names)
            """), {"names": [auth_role, owner_role]}).mappings().all()
            by_name = {row["rolname"]: row for row in roles}
            for name in (auth_role, owner_role):
                if name not in by_name:
                    failures.append(f"role does not exist: {name}")
            if failures:
                print("NOT READY:")
                for failure in failures:
                    print(f"- {failure}")
                return 1

            auth = by_name[auth_role]
            owner = by_name[owner_role]
            print(f"Authentication role: {auth_role} (LOGIN={auth['rolcanlogin']})")
            print(f"Migration role: {owner_role}")
            if not auth["rolcanlogin"]:
                failures.append("authentication role must be LOGIN")
            if auth["rolsuper"]:
                failures.append("authentication role is SUPERUSER")
            if auth["rolbypassrls"]:
                failures.append("authentication role has BYPASSRLS")
            if owner["rolcanlogin"]:
                print("WARNING: migration role can log in; prefer a NOLOGIN owner role")

            can_connect = connection.execute(text("""
                SELECT has_database_privilege(:role, current_database(), 'CONNECT')
            """), {"role": auth_role}).scalar_one()
            can_use_schema = connection.execute(text("""
                SELECT has_schema_privilege(:role, 'public', 'USAGE')
            """), {"role": auth_role}).scalar_one()
            if not can_connect:
                failures.append("authentication role lacks CONNECT on current database")
            if not can_use_schema:
                failures.append("authentication role lacks USAGE on public schema")

            membership = connection.execute(text("""
                SELECT pg_has_role(:auth_role, :owner_role, 'MEMBER')
            """), {"auth_role": auth_role, "owner_role": owner_role}).scalar_one()
            if membership:
                failures.append("authentication role inherits membership in migration role")

            owned = connection.execute(text("""
                SELECT c.relname
                FROM pg_class c
                JOIN pg_namespace n ON n.oid = c.relnamespace
                WHERE n.nspname = 'public'
                  AND c.relkind IN ('r', 'p')
                  AND c.relowner = (SELECT oid FROM pg_roles WHERE rolname = :role)
                ORDER BY c.relname
            """), {"role": auth_role}).scalars().all()
            if owned:
                failures.append("authentication role owns public relations: " + ", ".join(owned))

            for table, privileges in REQUIRED_TABLE_PRIVILEGES.items():
                exists = connection.execute(text("""
                    SELECT to_regclass(:relation) IS NOT NULL
                """), {"relation": "public." + table}).scalar_one()
                if not exists:
                    failures.append(f"required authentication table missing: {table}")
                    continue
                granted = []
                for privilege in privileges:
                    ok = connection.execute(text("""
                        SELECT has_table_privilege(:role, :relation, :privilege)
                    """), {
                        "role": auth_role,
                        "relation": "public." + table,
                        "privilege": privilege,
                    }).scalar_one()
                    if ok:
                        granted.append(privilege)
                    else:
                        failures.append(f"missing {privilege} on public.{table}")
                print(f"public.{table}: table privileges={','.join(granted) or '-'}")

            broad_user_select = connection.execute(text("""
                SELECT has_table_privilege(:role, 'public.users', 'SELECT')
            """), {"role": auth_role}).scalar_one()
            if broad_user_select:
                failures.append(
                    "authentication role has table-wide SELECT on users; "
                    "grant SELECT only on id, email, name, password and token_version"
                )

            for column in REQUIRED_USER_COLUMN_SELECTS:
                ok = connection.execute(text("""
                    SELECT has_column_privilege(
                        :role, 'public.users', :column_name, 'SELECT'
                    )
                """), {"role": auth_role, "column_name": column}).scalar_one()
                if not ok:
                    failures.append(f"missing SELECT on public.users.{column}")

            for column in REQUIRED_USER_COLUMN_UPDATES:
                ok = connection.execute(text("""
                    SELECT has_column_privilege(
                        :role, 'public.users', :column_name, 'UPDATE'
                    )
                """), {"role": auth_role, "column_name": column}).scalar_one()
                if not ok:
                    failures.append(f"missing UPDATE on public.users.{column}")

            for table in ("account_tokens", "refresh_tokens"):
                sequence_name = connection.execute(text("""
                    SELECT pg_get_serial_sequence(:table_name, 'id')
                """), {"table_name": "public." + table}).scalar_one()
                if sequence_name:
                    can_use = connection.execute(text("""
                        SELECT has_sequence_privilege(:role, :sequence_name, 'USAGE')
                    """), {"role": auth_role, "sequence_name": sequence_name}).scalar_one()
                    if not can_use:
                        failures.append(f"missing USAGE on sequence for public.{table}.id")

            for privilege in ("INSERT", "DELETE", "TRUNCATE", "REFERENCES", "TRIGGER"):
                has_extra = connection.execute(text("""
                    SELECT has_table_privilege(:role, 'public.users', :privilege)
                """), {"role": auth_role, "privilege": privilege}).scalar_one()
                if has_extra:
                    failures.append(f"authentication role has unexpected {privilege} on public.users")

            can_create_schema = connection.execute(text("""
                SELECT has_schema_privilege(:role, 'public', 'CREATE')
            """), {"role": auth_role}).scalar_one()
            if can_create_schema:
                failures.append("authentication role has CREATE on public schema")

            broad_update = connection.execute(text("""
                SELECT has_table_privilege(:role, 'public.users', 'UPDATE')
            """), {"role": auth_role}).scalar_one()
            if broad_update:
                failures.append(
                    "authentication role has table-wide UPDATE on users; "
                    "grant UPDATE only on password and token_version columns"
                )

        if failures:
            print("NOT READY:")
            for failure in failures:
                print(f"- {failure}")
            return 1

        print(
            "PASS: inspected pre-authentication role grants are present and "
            "the role is not a migration-role member or public-table owner."
        )
        print(
            "NOTE: this checks role eligibility only. It does not prove the "
            "FastAPI application uses a separate auth connection."
        )
        return 0
    finally:
        engine.dispose()


if __name__ == "__main__":
    sys.exit(main())
