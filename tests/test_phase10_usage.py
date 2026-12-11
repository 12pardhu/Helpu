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
    # The full suite creates many accounts from one test client IP. Raise the auth
    # limiter for this isolated quota test so it tests AI quota behavior, not IP throttling.
    monkeypatch.setenv("RATE_LIMIT_AUTH_PER_MINUTE", "10000")
    monkeypatch.setenv("REQUIRE_EMAIL_VERIFICATION", "false")
    monkeypatch.setenv("FREE_MONTHLY_AI_REQUESTS", "0")
    email = f"quota-{uuid.uuid4().hex}@example.com"
    created = asyncio.run(_request("POST", "/api/v1/auth/register", json={
        "email": email, "full_name": "Quota QA", "password": "correct-horse-battery"
    }))
    assert created.status_code == 201, created.text
    assert "access_token" in created.json(), created.text
    headers = {"Authorization": "Bearer " + created.json()["access_token"]}
    response = asyncio.run(_request("POST", "/api/v1/ai/ask", headers=headers, json={
        "prompt": "Explain a Python list.", "mode": "coding"
    }))
    assert response.status_code == 429
    assert "monthly AI request allowance" in response.json()["detail"]


def test_plan_catalog_uses_the_enforced_quota_defaults_and_environment_overrides():
    from helpu_services.usage import plan_catalog
    plans = {item["id"]: item for item in plan_catalog({})}
    assert plans["free"]["status"] == "available"
    assert plans["free"]["limits"] == {"audio_minutes_per_month": 30, "ai_requests_per_month": 100}
    assert plans["pro"]["status"] == "coming_soon"
    configured = {item["id"]: item for item in plan_catalog({
        "FREE_TRIAL_AUDIO_MINUTES": "15",
        "FREE_MONTHLY_AI_REQUESTS": "75",
        "PRO_AUDIO_MINUTES": "600",
        "PRO_MONTHLY_AI_REQUESTS": "2500",
    })}
    assert configured["free"]["limits"] == {"audio_minutes_per_month": 15, "ai_requests_per_month": 75}
    assert configured["pro"]["limits"] == {"audio_minutes_per_month": 600, "ai_requests_per_month": 2500}
