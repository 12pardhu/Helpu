"""Bounded, configurable in-process API rate limiting.

This store is intentionally process-local. Multi-instance deployments should use a
shared Redis/Valkey limiter before relying on cross-instance quotas.
"""
from collections import defaultdict, deque
from threading import Lock
from time import monotonic
import os


class RateLimitStore:
    def __init__(self, window_seconds: int = 60, max_keys: int = 20000):
        self.window_seconds = max(1, int(window_seconds))
        self.max_keys = max(100, int(max_keys))
        self._buckets = defaultdict(deque)
        self._lock = Lock()
        self._operations = 0

    def clear(self) -> None:
        """Clear all tracked buckets; useful for deterministic tests and maintenance."""
        with self._lock:
            self._buckets.clear()
            self._operations = 0

    def check(self, key: str, limit: int, now: float | None = None) -> tuple[bool, int, int]:
        """Return (allowed, retry_after_seconds, remaining_requests)."""
        current = monotonic() if now is None else float(now)
        cap = max(1, int(limit))
        with self._lock:
            bucket = self._buckets[key]
            cutoff = current - self.window_seconds
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= cap:
                retry = max(1, int(self.window_seconds - (current - bucket[0]) + 0.999))
                allowed, remaining = False, 0
            else:
                bucket.append(current)
                retry, allowed = 0, True
                remaining = max(0, cap - len(bucket))
            self._operations += 1
            if self._operations % 500 == 0 or len(self._buckets) > self.max_keys:
                stale_before = current - self.window_seconds
                for stored_key in list(self._buckets):
                    entries = self._buckets[stored_key]
                    while entries and entries[0] <= stale_before:
                        entries.popleft()
                    if not entries:
                        self._buckets.pop(stored_key, None)
                while len(self._buckets) > self.max_keys:
                    self._buckets.pop(next(iter(self._buckets)), None)
            return allowed, retry, remaining


def _positive_env(name: str, default: int, ceiling: int = 100000) -> int:
    try:
        value = int(os.getenv(name, str(default)))
    except (TypeError, ValueError):
        return default
    return min(ceiling, max(1, value))


def rate_limit_settings() -> dict[str, int]:
    return {
        "auth": _positive_env("RATE_LIMIT_AUTH_PER_MINUTE", 60, 10000),
        "ai": _positive_env("RATE_LIMIT_AI_PER_MINUTE", 45, 10000),
        "general": _positive_env("RATE_LIMIT_GENERAL_PER_MINUTE", 240, 20000),
    }
