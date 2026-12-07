import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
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
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["referrer-policy"] == "no-referrer"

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

def test_user_data_isolation():
    email_a = f"owner-{uuid.uuid4().hex}@example.com"
    email_b = f"other-{uuid.uuid4().hex}@example.com"
    def register(email):
        payload = {"email": email, "full_name": "HELPU QA", "password": "correct-horse-battery"}
        response = asyncio.run(request("POST", "/api/v1/auth/register", json=payload))
        assert response.status_code == 201
        return {"Authorization": f"Bearer {response.json()['access_token']}"}
    owner_headers = register(email_a)
    other_headers = register(email_b)
    created = asyncio.run(request("POST", "/api/v1/sessions", headers=owner_headers,
                                  json={"title": "Private session", "session_type": "meeting"}))
    sid = created.json()["id"]
    forbidden = asyncio.run(request("DELETE", f"/api/v1/sessions/{sid}", headers=other_headers))
    assert forbidden.status_code == 404
    still_there = asyncio.run(request("GET", "/api/v1/sessions", headers=owner_headers))
    assert any(item["id"] == sid for item in still_there.json())

def test_document_upload_and_private_listing():
    email = f"docs-{uuid.uuid4().hex}@example.com"
    payload = {"email": email, "full_name": "HELPU Docs QA", "password": "correct-horse-battery"}
    registered = asyncio.run(request("POST", "/api/v1/auth/register", json=payload))
    headers = {"Authorization": f"Bearer {registered.json()['access_token']}"}
    uploaded = asyncio.run(request("POST", "/api/v1/documents", headers=headers,
                                   files={"file": ("resume.txt", b"Python, FastAPI, PostgreSQL", "text/plain")}))
    assert uploaded.status_code == 201
    assert uploaded.json()["filename"] == "resume.txt"
    listed = asyncio.run(request("GET", "/api/v1/documents", headers=headers))
    assert any(item["id"] == uploaded.json()["id"] for item in listed.json())
