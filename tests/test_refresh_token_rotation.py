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


def _has_true_default(function, argument_name):
    positional = function.args.posonlyargs + function.args.args
    defaults = function.args.defaults
    defaulted = dict(zip(positional[-len(defaults):], defaults)) if defaults else {}
    value = defaulted.get(next((arg for arg in positional if arg.arg == argument_name), None))
    return isinstance(value, ast.Constant) and value.value is True


def test_refresh_token_helper_can_defer_commit_for_atomic_rotation():
    tree = ast.parse(APP.read_text(encoding="utf-8"))
    helper = _function(tree, "issue_refresh_token")
    assert _has_true_default(helper, "commit")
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

def test_refresh_plan_bootstrap_does_not_commit_while_token_row_is_locked():
    tree = ast.parse(APP.read_text(encoding="utf-8"))
    refresh = _function(tree, "refresh_auth")
    plan_calls = [
        node for node in ast.walk(refresh)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "ensure_user_plan"
    ]
    assert len(plan_calls) == 1
    assert any(
        keyword.arg == "commit"
        and isinstance(keyword.value, ast.Constant)
        and keyword.value.value is False
        for keyword in plan_calls[0].keywords
    )


def test_user_plan_helper_supports_deferred_commit():
    tree = ast.parse(APP.read_text(encoding="utf-8"))
    helper = _function(tree, "ensure_user_plan")
    assert _has_true_default(helper, "commit")
    commit_calls = [
        node for node in ast.walk(helper)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "commit"
    ]
    assert len(commit_calls) == 1
    parent_if = next(
        node for node in ast.walk(helper)
        if isinstance(node, ast.If) and commit_calls[0] in list(ast.walk(node))
    )
    assert isinstance(parent_if.test, ast.Name) and parent_if.test.id == "commit"

def test_one_time_account_token_consumers_lock_the_token_row():
    tree = ast.parse(APP.read_text(encoding="utf-8"))
    for name in ("reset_password", "verify_email", "verify_email_link"):
        function = _function(tree, name)
        calls = [
            node for node in ast.walk(function)
            if isinstance(node, ast.Call)
        ]
        assert any(
            isinstance(node.func, ast.Attribute)
            and node.func.attr == "with_for_update"
            for node in calls
        ), f"{name} must lock its one-time token row"


def test_account_token_issuance_is_not_mistaken_for_token_consumption():
    tree = ast.parse(APP.read_text(encoding="utf-8"))
    issuer = _function(tree, "issue_account_token")
    calls = [
        node for node in ast.walk(issuer)
        if isinstance(node, ast.Call)
    ]
    assert not any(
        isinstance(node.func, ast.Attribute)
        and node.func.attr == "with_for_update"
        for node in calls
    )

def test_password_reset_resolves_user_from_locked_secret_not_submitted_email():
    tree = ast.parse(APP.read_text(encoding="utf-8"))
    reset = _function(tree, "reset_password")
    calls = [node for node in ast.walk(reset) if isinstance(node, ast.Call)]
    token_lookup = next(
        node for node in calls
        if isinstance(node.func, ast.Attribute)
        and node.func.attr == "with_for_update"
    )
    assert any(
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "get"
        for node in ast.walk(reset)
    )
    assert not any(
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "select"
        and node.args
        and isinstance(node.args[0], ast.Name)
        and node.args[0].id == "User"
        for node in calls
    )
    assert token_lookup is not None


def test_password_reset_invalidates_existing_sessions():
    tree = ast.parse(APP.read_text(encoding="utf-8"))
    reset = _function(tree, "reset_password")
    source = ast.unparse(reset)
    assert "user.token_version" in source
    assert "select(RefreshToken)" in source
    assert "refresh_row.revoked = 1" in source or "refresh_row.revoked=1" in source


def test_verification_consumers_resolve_account_from_token_owner():
    tree = ast.parse(APP.read_text(encoding="utf-8"))
    for name in ("verify_email", "verify_email_link"):
        function = _function(tree, name)
        source = ast.unparse(function)
        assert "select(User)" not in source
        assert "s.get(User, row.user_id)" in source
        assert "with_for_update" in source
