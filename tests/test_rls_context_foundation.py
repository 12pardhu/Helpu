from pathlib import Path
import ast


ROOT = Path(__file__).resolve().parents[1]
MIGRATION = ROOT / "migrations" / "versions" / "0018_rls_context_helpers.py"
APP = ROOT / "helpu.py"


def _function(tree: ast.AST, name: str) -> ast.FunctionDef:
    return next(
        node for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name == name
    )


def _line_of_call(function: ast.FunctionDef, name: str) -> int:
    return min(
        node.lineno for node in ast.walk(function)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == name
    )


def test_postgres_context_helpers_are_invoker_safe_and_fail_closed():
    source = MIGRATION.read_text(encoding="utf-8")
    assert "nova_current_user_id" in source
    assert "nova_current_workspace_id" in source
    assert "current_setting('app.user_id', true)" in source
    assert "current_setting('app.workspace_id', true)" in source
    assert "value::numeric <= 9223372036854775807" in source
    assert "SECURITY DEFINER" not in source.upper()
    assert "ENABLE ROW LEVEL SECURITY" not in source.upper()
    assert "FORCE ROW LEVEL SECURITY" not in source.upper()


def test_http_auth_sets_context_before_loading_user_row():
    tree = ast.parse(APP.read_text(encoding="utf-8"))
    function = _function(tree, "current")
    assert _line_of_call(function, "set_tenant_context") < min(
        node.lineno for node in ast.walk(function)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "get"
    )


def test_transcription_websocket_sets_context_before_loading_user_row():
    tree = ast.parse(APP.read_text(encoding="utf-8"))
    function = _function(tree, "websocket_transcription")
    assert _line_of_call(function, "set_tenant_context") < min(
        node.lineno for node in ast.walk(function)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "get"
    )


def test_team_websocket_sets_context_before_loading_user_row():
    tree = ast.parse(APP.read_text(encoding="utf-8"))
    function = _function(tree, "team_session_socket")
    assert _line_of_call(function, "set_tenant_context") < min(
        node.lineno for node in ast.walk(function)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "get"
    )
