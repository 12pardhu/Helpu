import asyncio
import uuid
import httpx
import helpu
from helpu_services.reliability import RateLimitStore, rate_limit_settings


def test_rate_limit_store_enforces_window_and_recovers():
    store = RateLimitStore(window_seconds=60)
    assert store.check("client", 2, now=100) == (True, 0, 1)
    assert store.check("client", 2, now=101) == (True, 0, 0)
    allowed, retry, remaining = store.check("client", 2, now=102)
    assert allowed is False and retry > 0 and remaining == 0
    assert store.check("client", 2, now=161)[0] is True


def test_rate_limit_settings_are_bounded(monkeypatch):
    monkeypatch.setenv("RATE_LIMIT_AUTH_PER_MINUTE", "0")
    monkeypatch.setenv("RATE_LIMIT_AI_PER_MINUTE", "not-a-number")
    monkeypatch.setenv("RATE_LIMIT_GENERAL_PER_MINUTE", "999999")
    limits = rate_limit_settings()
    assert limits == {"auth": 1, "ai": 45, "general": 20000}


async def request(path):
    transport = httpx.ASGITransport(app=helpu.app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        return await client.get(path)


def test_api_rate_limit_returns_retry_headers(monkeypatch):
    monkeypatch.setenv("RATE_LIMIT_GENERAL_PER_MINUTE", "1")
    helpu.rate_limit_store = RateLimitStore()
    first = asyncio.run(request("/api/v1/subscription/plans"))
    second = asyncio.run(request("/api/v1/subscription/plans"))
    assert first.status_code == 200
    assert first.headers["x-ratelimit-limit"] == "1"
    assert first.headers["x-ratelimit-remaining"] == "0"
    assert second.status_code == 429
    assert int(second.headers["retry-after"]) >= 1
    assert second.headers["x-ratelimit-remaining"] == "0"
    monkeypatch.setenv("RATE_LIMIT_GENERAL_PER_MINUTE", "240")
    helpu.rate_limit_store = RateLimitStore()


def test_security_headers_are_present_on_health():
    response = asyncio.run(request("/health"))
    assert response.status_code == 200
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["referrer-policy"] == "no-referrer"
    assert "frame-ancestors 'none'" in response.headers["content-security-policy"]
