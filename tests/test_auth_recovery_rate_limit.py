import ast
from pathlib import Path

from helpu_services.reliability import RateLimitStore


ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "helpu.py"


def _function(tree, name):
    return next(
        node for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name == name
    )


def test_recovery_rate_limit_is_checked_before_account_lookup():
    tree = ast.parse(APP.read_text(encoding="utf-8"))
    for name, purpose in (
        ("request_password_reset", "password-reset"),
        ("request_verification", "email-verification"),
    ):
        function = _function(tree, name)
        calls = [
            node for node in function.body
            if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call)
        ]
        assert calls
        first = calls[0].value
        assert isinstance(first.func, ast.Name)
        assert first.func.id == "enforce_recovery_rate_limit"
        assert any(
            isinstance(arg, ast.Constant) and arg.value == purpose
            for arg in first.args
        )


def test_recovery_limiter_uses_longer_window_and_hmac_identity():
    tree = ast.parse(APP.read_text(encoding="utf-8"))
    function = _function(tree, "enforce_recovery_rate_limit")
    source = ast.unparse(function)
    assert "window_seconds=900" in ast.unparse(tree)
    assert "hmac.new" in source
    assert "email.strip().lower()" in source
    assert "status_code=429" in source
    def concatenations(node):
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            return concatenations(node.left) + concatenations(node.right)
        if isinstance(node, ast.Name):
            return [node.id]
        if isinstance(node, ast.Constant):
            return [node.value]
        return [None]

    parts = [
        concatenations(node)
        for node in ast.walk(function)
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add)
    ]
    assert ["purpose", ":email:", "identity"] in parts
    assert ["purpose", ":ip:", "ip_identity"] in parts


def test_rate_limit_store_blocks_at_limit_and_expires_old_entries():
    store = RateLimitStore(window_seconds=60)
    assert store.check("test-key", 2, now=100) == (True, 0, 1)
    assert store.check("test-key", 2, now=101) == (True, 0, 0)
    allowed, retry_after, remaining = store.check("test-key", 2, now=102)
    assert allowed is False
    assert retry_after > 0
    assert remaining == 0
    assert store.check("test-key", 2, now=161) == (True, 0, 1)
