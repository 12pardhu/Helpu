import ast
from pathlib import Path


APP = Path(__file__).resolve().parents[1] / "helpu.py"


def _function(tree, name):
    return next(
        node for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name == name
    )


def _call_line(function, name):
    return min(
        node.lineno for node in ast.walk(function)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == name
    )


def _attribute_call_line(function, attribute, owner=None):
    matches = [
        node.lineno for node in ast.walk(function)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == attribute
        and (
            owner is None
            or (isinstance(node.func.value, ast.Name) and node.func.value.id == owner)
        )
    ]
    return min(matches)


def test_registration_binds_context_after_user_creation_before_account_rows():
    tree = ast.parse(APP.read_text(encoding="utf-8"))
    function = _function(tree, "register")
    context = _call_line(function, "set_tenant_context")
    assert _attribute_call_line(function, "flush", "s") < context
    assert context < min(
        node.lineno for node in ast.walk(function)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "ensure_personal_workspace"
    )


def test_login_binds_context_only_after_password_verification():
    tree = ast.parse(APP.read_text(encoding="utf-8"))
    function = _function(tree, "login")
    assert _call_line(function, "checkpw") < _call_line(function, "set_tenant_context")
    assert _call_line(function, "set_tenant_context") < _call_line(function, "load_user_plan_view")


def test_refresh_binds_context_after_token_validation_before_user_lookup():
    tree = ast.parse(APP.read_text(encoding="utf-8"))
    function = _function(tree, "refresh_auth")
    context = _call_line(function, "set_tenant_context")
    assert _attribute_call_line(function, "scalar", "s") < context
    assert context < _attribute_call_line(function, "get", "s")


def test_logout_binds_context_before_revoking_resolved_token():
    tree = ast.parse(APP.read_text(encoding="utf-8"))
    function = _function(tree, "logout_auth")
    context = _call_line(function, "set_tenant_context")
    assert _attribute_call_line(function, "scalar", "s") < context
    revoke_lines = [
        node.lineno for node in ast.walk(function)
        if isinstance(node, ast.Assign)
        and any(isinstance(target, ast.Attribute) and target.attr == "revoked" for target in node.targets)
    ]
    assert revoke_lines and context < min(revoke_lines)


def test_pre_auth_routes_use_dedicated_auth_database_dependency():
    tree = ast.parse(APP.read_text(encoding="utf-8"))
    expected = {
        "login", "refresh_auth", "logout_auth", "request_password_reset",
        "reset_password", "request_verification", "verify_email", "verify_email_link",
    }
    routes = {
        node.name: node
        for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }
    for name in expected:
        fn = routes[name]
        dependency = next(
            node.args[0] for node in fn.args.defaults + fn.args.kw_defaults
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "Depends"
        )
        assert isinstance(dependency, ast.Name) and dependency.id == "auth_db", name


def test_registration_and_authenticated_user_dependency_stay_on_primary_database():
    tree = ast.parse(APP.read_text(encoding="utf-8"))
    routes = {
        node.name: node
        for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }
    for name in ("register", "current"):
        fn = routes[name]
        assert any(
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "Depends"
            and node.args and isinstance(node.args[0], ast.Name)
            and node.args[0].id == "db"
            for node in ast.walk(fn)
        ), name


def test_auth_login_and_refresh_load_plan_view_only_after_principal_validation():
    tree = ast.parse(APP.read_text(encoding="utf-8"))
    functions = {
        node.name: node
        for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }
    login = ast.unparse(functions["login"])
    refresh = ast.unparse(functions["refresh_auth"])
    assert login.index("checkpw") < login.index("load_user_plan_view")
    assert refresh.index("row.user_id") < refresh.index("load_user_plan_view")
    assert "ensure_user_plan" not in login
    assert "ensure_user_plan" not in refresh


def test_dedicated_auth_database_requires_expected_nonprivileged_postgres_role():
    source = APP.read_text(encoding="utf-8")
    assert 'os.getenv("NOVA_AUTH_RUNTIME_ROLE"' in source
    assert "NOVA_AUTH_DATABASE_URL must use PostgreSQL" in source
    assert "NOVA_AUTH_DATABASE_URL connected as an unexpected PostgreSQL role" in source
    assert "auth_identity[1] or auth_identity[2]" in source
    assert "auth_identity[0] == primary_role" in source
