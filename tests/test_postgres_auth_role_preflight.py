import ast
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "postgres_auth_role_preflight.py"


def test_auth_role_preflight_requires_distinct_auth_and_migration_roles():
    tree = ast.parse(SCRIPT.read_text(encoding="utf-8"))
    main = next(
        node for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name == "main"
    )
    source = ast.unparse(main)
    assert "NOVA_AUTH_RUNTIME_ROLE" in source
    assert "NOVA_MIGRATION_ROLE" in source
    assert "auth_role == owner_role" in source
    assert "rolsuper" in source
    assert "rolbypassrls" in source
    assert "pg_has_role" in source


def test_auth_role_preflight_checks_narrow_user_column_updates():
    source = SCRIPT.read_text(encoding="utf-8")
    assert 'REQUIRED_USER_COLUMN_SELECTS = ("id", "email", "name", "password", "token_version")' in source
    assert 'REQUIRED_USER_COLUMN_UPDATES = ("password", "token_version")' in source
    assert "has_column_privilege" in source
    assert "table-wide SELECT on users" in source
    assert "unexpected {privilege} on public.users" in source
    assert "has_schema_privilege" in source
    assert "has_column_privilege" in source
    assert "has_table_privilege(:role, 'public.users', 'UPDATE')" in source
    assert "authentication role has table-wide UPDATE on users" in source


def test_auth_role_preflight_is_read_only():
    import re

    tree = ast.parse(SCRIPT.read_text(encoding="utf-8"))
    sql_and_messages = [
        node.value for node in ast.walk(tree)
        if isinstance(node, ast.Constant) and isinstance(node.value, str)
    ]
    ddl = re.compile(r"^(CREATE|ALTER|GRANT|REVOKE|DROP)\s+(ROLE|TABLE|SCHEMA|DATABASE)\b", re.I)
    assert not any(ddl.search(value.strip()) for value in sql_and_messages)
