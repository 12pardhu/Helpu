"""Server-side usage allowance calculations for HELPU."""
from __future__ import annotations
import os

DEFAULT_AUDIO_MINUTES = {"free": 30, "pro": 3000, "premium": 10000}


def audio_allowance_seconds(plan: str, environ: dict[str, str] | None = None) -> int:
    values = os.environ if environ is None else environ
    normalized = (plan or "free").lower()
    default = DEFAULT_AUDIO_MINUTES.get(normalized, DEFAULT_AUDIO_MINUTES["free"])
    key = normalized.upper() + "_TRIAL_AUDIO_MINUTES" if normalized == "free" else normalized.upper() + "_AUDIO_MINUTES"
    try:
        minutes = int(values.get(key, str(default)))
    except (TypeError, ValueError):
        minutes = default
    return max(0, min(minutes, 100000)) * 60


def remaining_allowance_seconds(limit_seconds: int, used_seconds: int) -> int:
    return max(0, max(0, int(limit_seconds)) - max(0, int(used_seconds)))


DEFAULT_AI_REQUESTS = {"free": 100, "pro": 1000, "premium": 10000}


def ai_request_allowance(plan: str, environ: dict[str, str] | None = None) -> int:
    values = os.environ if environ is None else environ
    normalized = (plan or "free").lower()
    default = DEFAULT_AI_REQUESTS.get(normalized, DEFAULT_AI_REQUESTS["free"])
    key = normalized.upper() + "_MONTHLY_AI_REQUESTS"
    try:
        count = int(values.get(key, str(default)))
    except (TypeError, ValueError):
        count = default
    return max(0, min(count, 10000000))


def remaining_requests(limit: int, used: int) -> int:
    return max(0, max(0, int(limit)) - max(0, int(used)))


PLAN_FEATURES = {
    "free": ["Web copilot", "Windows desktop beta", "Document and resume upload", "Meeting summary", "Basic usage analytics"],
    "pro": ["Everything in Free", "Expanded AI and audio allowances", "Priority workspace workflows"],
    "premium": ["Everything in Pro", "Highest AI and audio allowances", "Advanced team workflows"],
}


def plan_catalog(environ: dict[str, str] | None = None) -> list[dict]:
    """Return the public plan catalogue with the same limits used by quota enforcement."""
    values = os.environ if environ is None else environ
    result = []
    for plan, name, status in (
        ("free", "Free", "available"),
        ("pro", "Pro", "coming_soon"),
        ("premium", "Premium", "coming_soon"),
    ):
        result.append({
            "id": plan,
            "name": name,
            "status": status,
            "features": list(PLAN_FEATURES[plan]),
            "limits": {
                "audio_minutes_per_month": audio_allowance_seconds(plan, values) // 60,
                "ai_requests_per_month": ai_request_allowance(plan, values),
            },
        })
    return result
