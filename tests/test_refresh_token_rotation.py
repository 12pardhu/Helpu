import ast
from pathlib import Path


APP = Path(__file__).resolve().parents[1] / "helpu.py"


def _function(tree, name):
    return next(
        node for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name == name
    )


def test_refresh_rotation_locks_existing_token_and_commits_replacement_atomically():
    tree = ast.parse(APP.read_text(encoding="utf-8"))
    refresh = _function(tree, "refresh_auth")
    calls = [
        node for node in ast.walk(refresh)
        if isinstance(node, ast.Call)
    ]
    assert any(
        isinstance(node.func, ast.Attribute)
        and node.func.attr == "with_for_update"
        for node in calls
    )
    replacement_calls = [
        node for node in calls
        if isinstance(node.func, ast.Name)
        and node.func.id == "issue_refresh_token"
    ]
    assert len(replacement_calls) == 1
    assert any(
        keyword.arg == "commit"
        and isinstance(keyword.value, ast.Constant)
        and keyword.value.value is False
        for keyword in replacement_calls[0].keywords
    )
    assert any(
        isinstance(node.func, ast.Attribute) and node.func.attr == "commit"
        for node in calls
    )


def test_refresh_token_helper_can_defer_commit_for_atomic_rotation():
    tree = ast.parse(APP.read_text(encoding="utf-8"))
    helper = _function(tree, "issue_refresh_token")
    assert any(
        arg.arg == "commit" and isinstance(arg.default, ast.Constant)
        and arg.default.value is True
        for arg in helper.args.args[-1:]
    )
    assert any(
        isinstance(node, ast.If)
        and any(
            isinstance(child, ast.Call)
            and isinstance(child.func, ast.Attribute)
            and child.func.attr == "commit"
            for child in ast.walk(node)
        )
        for node in ast.walk(helper)
    )
