import asyncio
import hashlib
import hmac
import json
import time
import uuid
import httpx

from helpu import app


async def req(method, path, **kwargs):
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        return await client.request(method, path, **kwargs)


def auth():
    email = f"billing-{uuid.uuid4().hex}@example.com"
    created = asyncio.run(req("POST", "/api/v1/auth/register", json={
        "email": email, "full_name": "Billing QA", "password": "correct-horse-battery"
    }))
    assert created.status_code == 201
    return {"Authorization": "Bearer " + created.json()["access_token"]}


def stripe_signature(payload: bytes, secret: str, timestamp: int) -> str:
    signed = str(timestamp).encode() + b"." + payload
    digest = hmac.new(secret.encode(), signed, hashlib.sha256).hexdigest()
    return f"t={timestamp},v1={digest}"


def test_checkout_fails_closed_without_stripe_configuration(monkeypatch):
    monkeypatch.delenv("NOVA_PAYMENTS_ENABLED", raising=False)
    for key in ("STRIPE_SECRET_KEY", "STRIPE_AUDIO_CREDIT_PRICE_ID", "STRIPE_WEBHOOK_SECRET"):
        monkeypatch.delenv(key, raising=False)
    headers = auth()
    response = asyncio.run(req("POST", "/api/v1/billing/checkout", headers=headers, json={}))
    assert response.status_code == 503
    assert "disabled for the NOVA launch" in response.json()["detail"]


def test_verified_stripe_webhook_grants_credits_once(monkeypatch):
    monkeypatch.setenv("NOVA_PAYMENTS_ENABLED", "true")
    secret = "phase10-test-webhook-secret"
    monkeypatch.setenv("STRIPE_WEBHOOK_SECRET", secret)
    headers = auth()
    user = asyncio.run(req("GET", "/api/v1/auth/me", headers=headers)).json()
    event = {
        "id": "evt_phase10_" + uuid.uuid4().hex,
        "type": "checkout.session.completed",
        "data": {"object": {
            "id": "cs_phase10_test",
            "payment_status": "paid",
            "payment_intent": "pi_phase10_test",
            "metadata": {"user_id": str(user["id"]), "credit_seconds": "1800"}
        }}
    }
    payload = json.dumps(event,separators=(",",":")).encode()
    timestamp = int(time.time())
    signature = stripe_signature(payload,secret,timestamp)
    first = asyncio.run(req("POST","/api/v1/webhooks/stripe",content=payload,headers={"Stripe-Signature":signature,"Content-Type":"application/json"}))
    second = asyncio.run(req("POST","/api/v1/webhooks/stripe",content=payload,headers={"Stripe-Signature":signature,"Content-Type":"application/json"}))
    balance = asyncio.run(req("GET","/api/v1/billing/credits",headers=headers))
    assert first.status_code == 200 and first.json()["processed"] is True
    assert second.status_code == 200 and second.json()["duplicate"] is True
    assert balance.json()["personal_credit_seconds"] == 1800


def test_stripe_webhook_rejects_invalid_signature(monkeypatch):
    monkeypatch.setenv("NOVA_PAYMENTS_ENABLED", "true")
    monkeypatch.setenv("STRIPE_WEBHOOK_SECRET","phase10-secret")
    payload=b'{"id":"evt_invalid","type":"checkout.session.completed","data":{"object":{}}}'
    response=asyncio.run(req("POST","/api/v1/webhooks/stripe",content=payload,headers={"Stripe-Signature":"t=1,v1=bad","Content-Type":"application/json"}))
    assert response.status_code == 400


def test_verified_webhook_grants_organization_credits(monkeypatch):
    monkeypatch.setenv("NOVA_PAYMENTS_ENABLED", "true")
    secret = "phase10-team-webhook-secret"
    monkeypatch.setenv("STRIPE_WEBHOOK_SECRET", secret)
    headers = auth()
    user = asyncio.run(req("GET", "/api/v1/auth/me", headers=headers)).json()
    team = asyncio.run(req("POST", "/api/v1/teams", headers=headers, json={"name": "Credit Pool"}))
    event = {
        "id": "evt_team_" + uuid.uuid4().hex,
        "type": "checkout.session.completed",
        "data": {"object": {
            "id": "cs_team_test", "payment_status": "paid", "payment_intent": "pi_team_test",
            "metadata": {"user_id": str(user["id"]), "team_id": str(team.json()["id"]), "credit_seconds": "2400"}
        }}
    }
    payload = json.dumps(event,separators=(",",":")).encode()
    timestamp = int(time.time())
    response = asyncio.run(req("POST","/api/v1/webhooks/stripe",content=payload,headers={"Stripe-Signature":stripe_signature(payload,secret,timestamp),"Content-Type":"application/json"}))
    credits = asyncio.run(req("GET","/api/v1/billing/credits",headers=headers)).json()
    assert response.status_code == 200
    assert next(row for row in credits["teams"] if row["team_id"] == team.json()["id"])["credit_seconds"] == 2400



def test_payments_stay_disabled_even_when_stripe_credentials_exist(monkeypatch):
    monkeypatch.setenv("STRIPE_SECRET_KEY", "sk_test_placeholder")
    monkeypatch.setenv("STRIPE_AUDIO_CREDIT_PRICE_ID", "price_test_placeholder")
    monkeypatch.setenv("STRIPE_WEBHOOK_SECRET", "whsec_test_placeholder")
    monkeypatch.delenv("NOVA_PAYMENTS_ENABLED", raising=False)
    headers = auth()
    overview = asyncio.run(req("GET", "/api/v1/billing/overview", headers=headers))
    checkout = asyncio.run(req("POST", "/api/v1/billing/checkout", headers=headers, json={}))
    assert overview.status_code == 200
    assert overview.json()["checkout_enabled"] is False
    assert "disabled for the NOVA launch" in overview.json()["message"]
    assert checkout.status_code == 503
    assert "disabled for the NOVA launch" in checkout.json()["detail"]


def test_stripe_webhook_is_disabled_for_nova_launch_by_default(monkeypatch):
    monkeypatch.setenv("STRIPE_WEBHOOK_SECRET", "whsec_test_placeholder")
    monkeypatch.delenv("NOVA_PAYMENTS_ENABLED", raising=False)
    response = asyncio.run(req("POST", "/api/v1/webhooks/stripe", content=b"{}", headers={"Content-Type": "application/json"}))
    assert response.status_code == 503
    assert "disabled for the NOVA launch" in response.json()["detail"]


def test_subscription_catalog_exposes_real_limits_and_keeps_paid_plans_unavailable(monkeypatch):
    monkeypatch.delenv("NOVA_PAYMENTS_ENABLED", raising=False)
    response = asyncio.run(req("GET", "/api/v1/subscription/plans"))
    assert response.status_code == 200
    payload = response.json()
    free = next(item for item in payload["plans"] if item["id"] == "free")
    pro = next(item for item in payload["plans"] if item["id"] == "pro")
    assert free["limits"] == {"audio_minutes_per_month": 30, "ai_requests_per_month": 100}
    assert pro["status"] == "coming_soon"
    assert payload["payment_configured"] is False


def test_subscription_status_reports_current_entitlements(monkeypatch):
    monkeypatch.delenv("NOVA_PAYMENTS_ENABLED", raising=False)
    headers = auth()
    response = asyncio.run(req("GET", "/api/v1/subscription/status", headers=headers))
    assert response.status_code == 200
    payload = response.json()
    assert payload["plan"] == "free"
    assert payload["payment_configured"] is False
    assert payload["ai_quota"]["limit_requests"] == 100
    assert payload["audio_quota"]["limit_seconds"] == 1800
