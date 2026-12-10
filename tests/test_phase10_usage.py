from helpu_services.usage import audio_allowance_seconds, remaining_allowance_seconds


def test_free_audio_trial_defaults_to_thirty_minutes():
    assert audio_allowance_seconds("free", {}) == 30 * 60


def test_audio_allowance_can_be_configured_per_plan():
    assert audio_allowance_seconds("free", {"FREE_TRIAL_AUDIO_MINUTES": "12"}) == 12 * 60
    assert audio_allowance_seconds("pro", {"PRO_AUDIO_MINUTES": "240"}) == 240 * 60


def test_invalid_audio_allowance_uses_safe_default_and_negative_is_clamped():
    assert audio_allowance_seconds("free", {"FREE_TRIAL_AUDIO_MINUTES": "bad"}) == 30 * 60
    assert audio_allowance_seconds("free", {"FREE_TRIAL_AUDIO_MINUTES": "-2"}) == 0


def test_remaining_audio_allowance_never_goes_below_zero():
    assert remaining_allowance_seconds(1800, 500) == 1300
    assert remaining_allowance_seconds(1800, 2000) == 0



def test_ai_request_allowance_has_plan_defaults_and_configuration():
    from helpu_services.usage import ai_request_allowance, remaining_requests
    assert ai_request_allowance("free", {}) == 100
    assert ai_request_allowance("pro", {"PRO_MONTHLY_AI_REQUESTS": "500"}) == 500
    assert remaining_requests(100, 30) == 70
    assert remaining_requests(100, 120) == 0


import asyncio
import uuid
import httpx
from helpu import app


async def _request(method, path, **kwargs):
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        return await client.request(method, path, **kwargs)


def test_ai_request_quota_is_enforced_by_api(monkeypatch):
    monkeypatch.setenv("FREE_MONTHLY_AI_REQUESTS", "0")
    email = f"quota-{uuid.uuid4().hex}@example.com"
    created = asyncio.run(_request("POST", "/api/v1/auth/register", json={
        "email": email, "full_name": "Quota QA", "password": "correct-horse-battery"
    }))
    headers = {"Authorization": "Bearer " + created.json()["access_token"]}
    response = asyncio.run(_request("POST", "/api/v1/ai/ask", headers=headers, json={
        "prompt": "Explain a Python list.", "mode": "coding"
    }))
    assert response.status_code == 429
    assert "monthly AI request allowance" in response.json()["detail"]
