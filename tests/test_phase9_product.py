import asyncio
import uuid
import httpx

from helpu import app


async def req(method, path, **kwargs):
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        return await client.request(method, path, **kwargs)


def auth(email=None):
    email = email or f"phase9-{uuid.uuid4().hex}@example.com"
    created = asyncio.run(req("POST", "/api/v1/auth/register", json={
        "email": email, "full_name": "Phase Nine QA", "password": "correct-horse-battery"
    }))
    assert created.status_code == 201
    return {"Authorization": "Bearer " + created.json()["access_token"]}, email


def new_session(headers):
    response = asyncio.run(req("POST", "/api/v1/sessions", headers=headers, json={
        "title": "Phase Nine shareable session", "session_type": "interview"
    }))
    assert response.status_code == 201
    return response.json()["id"]


def test_settings_accept_supported_theme_and_language_preferences():
    headers, _ = auth()
    saved = asyncio.run(req("PUT", "/api/v1/settings", headers=headers, json={
        "preferences": {"theme": "light", "language": "te"}
    }))
    assert saved.status_code == 200
    assert saved.json()["preferences"]["theme"] == "light"
    assert saved.json()["preferences"]["language"] == "te"


def test_settings_reject_unknown_theme_and_language():
    headers, _ = auth()
    bad_theme = asyncio.run(req("PUT", "/api/v1/settings", headers=headers, json={"preferences": {"theme": "neon"}}))
    bad_language = asyncio.run(req("PUT", "/api/v1/settings", headers=headers, json={"preferences": {"language": "xx"}}))
    assert bad_theme.status_code == 422
    assert bad_language.status_code == 422


def test_session_share_is_read_only_and_revocable():
    headers, _ = auth()
    sid = new_session(headers)
    created = asyncio.run(req("POST", f"/api/v1/sessions/{sid}/share", headers=headers, json={"expires_hours": 24}))
    assert created.status_code == 201
    token = created.json()["token"]
    assert created.json()["read_only"] is True
    shared = asyncio.run(req("GET", f"/api/v1/shared/{token}"))
    assert shared.status_code == 200
    assert shared.json()["read_only"] is True
    revoked = asyncio.run(req("DELETE", f"/api/v1/sessions/{sid}/share/{created.json()['id']}", headers=headers))
    assert revoked.status_code == 204
    assert asyncio.run(req("GET", f"/api/v1/shared/{token}")).status_code == 404


def test_session_share_does_not_allow_cross_account_creation_or_revocation():
    owner, _ = auth()
    other, _ = auth()
    sid = new_session(owner)
    denied = asyncio.run(req("POST", f"/api/v1/sessions/{sid}/share", headers=other, json={"expires_hours": 24}))
    assert denied.status_code == 404
    assert asyncio.run(req("POST", f"/api/v1/sessions/{sid}/share", headers=owner, json={"expires_hours": 24})).status_code == 201


def test_team_invites_are_email_bound_and_accept_once():
    owner, _ = auth()
    invitee, invitee_email = auth()
    team = asyncio.run(req("POST", "/api/v1/teams", headers=owner, json={"name": "Product QA"}))
    assert team.status_code == 201
    invite = asyncio.run(req("POST", f"/api/v1/teams/{team.json()['id']}/invites", headers=owner, json={
        "email": invitee_email, "role": "viewer"
    }))
    assert invite.status_code == 201
    token = invite.json()["token"]
    accepted = asyncio.run(req("POST", "/api/v1/teams/invites/accept", headers=invitee, json={"token": token}))
    assert accepted.status_code == 200
    assert accepted.json()["role"] == "viewer"
    assert asyncio.run(req("POST", "/api/v1/teams/invites/accept", headers=invitee, json={"token": token})).status_code == 404


def test_team_invite_rejects_wrong_account():
    owner, _ = auth()
    _, invited_email = auth()
    other, _ = auth()
    team = asyncio.run(req("POST", "/api/v1/teams", headers=owner, json={"name": "Engineering"}))
    invite = asyncio.run(req("POST", f"/api/v1/teams/{team.json()['id']}/invites", headers=owner, json={
        "email": invited_email, "role": "member"
    }))
    denied = asyncio.run(req("POST", "/api/v1/teams/invites/accept", headers=other, json={"token": invite.json()["token"]}))
    assert denied.status_code == 403


def test_usage_and_billing_foundations_are_explicit_about_disabled_checkout():
    headers, _ = auth()
    usage = asyncio.run(req("GET", "/api/v1/usage/summary", headers=headers))
    billing = asyncio.run(req("GET", "/api/v1/billing/overview", headers=headers))
    assert usage.status_code == 200
    assert usage.json()["quota_enforced"] is True
    assert "ai_quota" in usage.json()
    assert "audio_quota" in usage.json()
    assert billing.status_code == 200
    assert billing.json()["checkout_enabled"] is False
    assert billing.json()["invoices"] == []
