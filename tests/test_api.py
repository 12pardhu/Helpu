import asyncio
import uuid
import httpx
from helpu import app

async def request(method, path, **kwargs):
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        return await client.request(method, path, **kwargs)

def test_health():
    response = asyncio.run(request("GET", "/health"))
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

def test_registration_login_profile_and_sessions():
    email = f"qa-{uuid.uuid4().hex}@example.com"
    payload = {"email": email, "full_name": "HELPU QA", "password": "correct-horse-battery"}
    registered = asyncio.run(request("POST", "/api/v1/auth/register", json=payload))
    assert registered.status_code == 201
    token = registered.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    profile = asyncio.run(request("GET", "/api/v1/auth/me", headers=headers))
    assert profile.status_code == 200
    assert profile.json()["email"] == email
    created = asyncio.run(request("POST", "/api/v1/sessions", headers=headers,
                                  json={"title": "QA interview", "session_type": "interview"}))
    assert created.status_code == 201
    sid = created.json()["id"]
    listed = asyncio.run(request("GET", "/api/v1/sessions", headers=headers))
    assert any(item["id"] == sid for item in listed.json())
    unauthorized = asyncio.run(request("GET", "/api/v1/sessions"))
    assert unauthorized.status_code == 401

def test_duplicate_registration_rejected():
    email = f"duplicate-{uuid.uuid4().hex}@example.com"
    payload = {"email": email, "full_name": "HELPU QA", "password": "correct-horse-battery"}
    first = asyncio.run(request("POST", "/api/v1/auth/register", json=payload))
    second = asyncio.run(request("POST", "/api/v1/auth/register", json=payload))
    assert first.status_code == 201
    assert second.status_code == 409
