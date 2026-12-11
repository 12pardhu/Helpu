"""Workspace context is bound only after server-side authorization succeeds."""
import ast
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "helpu.py"


def _function(tree: ast.AST, name: str) -> ast.FunctionDef:
    return next(
        node for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name == name
    )


def test_workspace_context_is_bound_after_membership_and_role_checks():
    tree = ast.parse(APP.read_text(encoding="utf-8"))
    function = _function(tree, "resolve_workspace")

    context_calls = [
        node for node in ast.walk(function)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "set_tenant_context"
    ]
    assert len(context_calls) == 1
    context_call = context_calls[0]

    authorization_guards = [
        node for node in ast.walk(function)
        if isinstance(node, ast.If)
        and (
            "row" in ast.unparse(node.test)
            or "membership" in ast.unparse(node.test)
        )
    ]
    assert authorization_guards
    assert context_call.lineno > max(node.lineno for node in authorization_guards)

    # The context must use the authenticated user and the workspace returned
    # by the validated membership lookup, never the raw request parameter.
    assert len(context_call.args) == 3
    assert ast.unparse(context_call.args[0]) == "s"
    assert ast.unparse(context_call.args[1]) == "user.id"
    assert ast.unparse(context_call.args[2]) == "row.id"


def test_workspace_context_binding_precedes_resolver_return():
    tree = ast.parse(APP.read_text(encoding="utf-8"))
    function = _function(tree, "resolve_workspace")
    context_line = next(
        node.lineno for node in ast.walk(function)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "set_tenant_context"
    )
    return_lines = [
        node.lineno for node in ast.walk(function)
        if isinstance(node, ast.Return)
        and isinstance(node.value, ast.Name)
        and node.value.id == "row"
    ]
    assert return_lines
    assert context_line < min(return_lines)
