import ast
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "postgres_auth_role_preflight.py"


def test_auth_role_preflight_requires_distinct_auth_and_migration_roles():
    tree = ast.parse(SCRIPT.read_text(encoding="utf-8"))
    main = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "main")
    source = ast.unparse(main)
    assert "NOVA_AUTH_RUNTIME_ROLE" in source
    assert "NOVA_MIGRATION_ROLE" in source
    assert "auth_role == owner_role" in source
    assert "rolsuper" in source
    assert "rolbypassrls" in source
    assert "pg_has_role" in source


def test_auth_role_preflight_requires_column_only_grants_for_every_auth_table():
    tree = ast.parse(SCRIPT.read_text(encoding="utf-8"))
    constants = {
        node.targets[0].id: ast.literal_eval(node.value)
        for node in tree.body
        if isinstance(node, ast.Assign)
        and len(node.targets) == 1
        and isinstance(node.targets[0], ast.Name)
        and node.targets[0].id in {"REQUIRED_COLUMN_PRIVILEGES", "FORBIDDEN_TABLE_PRIVILEGES"}
    }
    required = constants["REQUIRED_COLUMN_PRIVILEGES"]
    assert required["users"]["SELECT"] == ("id", "email", "name", "password", "token_version", "created")
    assert required["users"]["UPDATE"] == ("password", "token_version")
    assert required["account_tokens"]["UPDATE"] == ("used",)
    assert required["refresh_tokens"]["UPDATE"] == ("revoked",)
    assert required["email_status"]["UPDATE"] == ("verified", "verified_at")
    assert set(required) == {"users", "account_tokens", "refresh_tokens", "email_status"}
    assert "DELETE" in constants["FORBIDDEN_TABLE_PRIVILEGES"]
    assert '("account_tokens", "refresh_tokens", "email_status")' in source
    source = SCRIPT.read_text(encoding="utf-8")
    assert "has_column_privilege" in source
    assert "has_table_privilege" in source
    assert "table-wide {privilege}" in source


def test_auth_role_preflight_is_read_only():
    import re

    tree = ast.parse(SCRIPT.read_text(encoding="utf-8"))
    sql_and_messages = [
        node.value for node in ast.walk(tree)
        if isinstance(node, ast.Constant) and isinstance(node.value, str)
    ]
    ddl = re.compile(r"^(CREATE|ALTER|GRANT|REVOKE|DROP)\s+(ROLE|TABLE|SCHEMA|DATABASE)\b", re.I)
    assert not any(ddl.search(value.strip()) for value in sql_and_messages)
