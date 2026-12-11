"""Regression checks for tenant context in workspace administration flows."""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "helpu.py"


def _functions():
    tree = ast.parse(APP.read_text(encoding="utf-8"))
    return {
        node.name: node
        for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }


def _calls(function, name):
    return [
        node for node in ast.walk(function)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == name
    ]


def _context_call(function):
    calls = _calls(function, "set_tenant_context")
    assert len(calls) == 1
    call = calls[0]
    assert [ast.unparse(arg) for arg in call.args] == [
        "s", "u.id", "workspace.id"
    ]
    return call


def test_workspace_admin_context_binds_only_after_both_memberships_are_checked():
    fn = _functions()["workspace_admin_context"]
    call = _context_call(fn)
    source = ast.unparse(fn)
    assert "WorkspaceMembership" in source
    assert "OrganizationMembership" in source
    assert source.index("raise HTTPException(403") < call.lineno
    assert call.lineno < next(
        node.lineno for node in ast.walk(fn)
        if isinstance(node, ast.Return)
    )


def test_direct_workspace_member_add_binds_after_admin_authorization():
    fn = _functions()["add_workspace_member"]
    call = _context_call(fn)
    checks = [
        node.lineno for node in ast.walk(fn)
        if isinstance(node, ast.If)
        and "actor" in ast.unparse(node.test)
        and "org_actor" in ast.unparse(node.test)
    ]
    assert checks and call.lineno > max(checks)


def test_workspace_invite_admin_routes_bind_context_after_authorization():
    functions = _functions()
    for name in (
        "create_workspace_invite",
        "list_workspace_invites",
        "revoke_workspace_invite",
    ):
        fn = functions[name]
        call = _context_call(fn)
        checks = [
            node.lineno for node in ast.walk(fn)
            if isinstance(node, ast.If)
            and "actor" in ast.unparse(node.test)
            and "org_actor" in ast.unparse(node.test)
        ]
        assert checks and call.lineno > max(checks), name


def test_invite_acceptance_binds_workspace_after_token_and_email_validation():
    fn = _functions()["accept_workspace_invite"]
    call = _context_call(fn)
    source = ast.unparse(fn)
    assert source.index("invite.token_hash") < call.lineno
    assert source.index("invite.invited_email") < call.lineno
    assert source.index("workspace.status") < call.lineno
    assert call.lineno < next(
        node.lineno for node in ast.walk(fn)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "commit"
    )
