"""Read-only preflight for a dedicated NOVA pre-authentication PostgreSQL role.

This does not create roles or grants and does not change application connection
wiring. Run only against a disposable/staging database before considering the
separate authentication connection rollout.
"""
import os
import sys

from sqlalchemy import create_engine, text


# ORM entity reads select every mapped column; Python-side defaults are sent
# for created/used/revoked/verified fields on inserts.
REQUIRED_COLUMN_PRIVILEGES = {
    "users": {
        "SELECT": ("id", "email", "name", "password", "token_version", "created"),
        "UPDATE": ("password", "token_version"),
    },
    "account_tokens": {
        "SELECT": ("id", "user_id", "purpose", "token_hash", "expires", "used", "created"),
        "INSERT": ("user_id", "purpose", "token_hash", "expires", "used", "created"),
        "UPDATE": ("used",),
    },
    "refresh_tokens": {
        "SELECT": ("id", "user_id", "token_hash", "expires", "revoked", "created"),
        "INSERT": ("user_id", "token_hash", "expires", "revoked", "created"),
        "UPDATE": ("revoked",),
    },
    "email_status": {
        "SELECT": ("id", "user_id", "verified", "verified_at"),
        "INSERT": ("user_id", "verified", "verified_at"),
        "UPDATE": ("verified", "verified_at"),
    },
}
FORBIDDEN_TABLE_PRIVILEGES = ("SELECT", "INSERT", "UPDATE", "DELETE", "TRUNCATE", "REFERENCES", "TRIGGER")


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

            if not connection.execute(text("""
                SELECT has_database_privilege(:role, current_database(), 'CONNECT')
            """), {"role": auth_role}).scalar_one():
                failures.append("authentication role lacks CONNECT on current database")
            if not connection.execute(text("""
                SELECT has_schema_privilege(:role, 'public', 'USAGE')
            """), {"role": auth_role}).scalar_one():
                failures.append("authentication role lacks USAGE on public schema")
            if connection.execute(text("""
                SELECT has_schema_privilege(:role, 'public', 'CREATE')
            """), {"role": auth_role}).scalar_one():
                failures.append("authentication role has CREATE on public schema")

            if connection.execute(text("""
                SELECT pg_has_role(:auth_role, :owner_role, 'MEMBER')
            """), {"auth_role": auth_role, "owner_role": owner_role}).scalar_one():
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

            for table, privilege_columns in REQUIRED_COLUMN_PRIVILEGES.items():
                relation = "public." + table
                if not connection.execute(text("""
                    SELECT to_regclass(:relation) IS NOT NULL
                """), {"relation": relation}).scalar_one():
                    failures.append(f"required authentication table missing: {table}")
                    continue

                for privilege, columns in privilege_columns.items():
                    broad = connection.execute(text("""
                        SELECT has_table_privilege(:role, :relation, :privilege)
                    """), {"role": auth_role, "relation": relation, "privilege": privilege}).scalar_one()
                    if broad:
                        failures.append(
                            f"authentication role has table-wide {privilege} on {relation}; "
                            f"grant only the required columns: {', '.join(columns)}"
                        )
                    for column in columns:
                        granted = connection.execute(text("""
                            SELECT has_column_privilege(
                                :role, :relation, :column_name, :privilege
                            )
                        """), {
                            "role": auth_role,
                            "relation": relation,
                            "column_name": column,
                            "privilege": privilege,
                        }).scalar_one()
                        if not granted:
                            failures.append(f"missing {privilege} on {relation}.{column}")

                for privilege in FORBIDDEN_TABLE_PRIVILEGES:
                    if privilege in privilege_columns:
                        continue
                    extra = connection.execute(text("""
                        SELECT has_table_privilege(:role, :relation, :privilege)
                    """), {"role": auth_role, "relation": relation, "privilege": privilege}).scalar_one()
                    if extra:
                        failures.append(f"authentication role has unexpected {privilege} on {relation}")

            for table in ("account_tokens", "refresh_tokens", "email_status"):
                sequence_name = connection.execute(text("""
                    SELECT pg_get_serial_sequence(:table_name, 'id')
                """), {"table_name": "public." + table}).scalar_one()
                if sequence_name:
                    if not connection.execute(text("""
                        SELECT has_sequence_privilege(:role, :sequence_name, 'USAGE')
                    """), {"role": auth_role, "sequence_name": sequence_name}).scalar_one():
                        failures.append(f"missing USAGE on sequence for public.{table}.id")

        if failures:
            print("NOT READY:")
            for failure in failures:
                print(f"- {failure}")
            return 1

        print("PASS: required column-level auth grants are present; broad table grants are absent.")
        print("NOTE: this checks role eligibility only; FastAPI still needs a separate auth connection.")
        return 0
    finally:
        engine.dispose()


if __name__ == "__main__":
    sys.exit(main())
