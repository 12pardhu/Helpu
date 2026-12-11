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
    assert _call_line(function, "set_tenant_context") < _call_line(function, "ensure_user_plan")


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
