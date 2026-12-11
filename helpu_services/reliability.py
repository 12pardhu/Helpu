"""Configurable rate limiting with optional shared Redis/Valkey storage.

When REDIS_URL is configured, all instances share atomic sliding-window buckets.
Without it, the bounded in-process store remains a development/single-instance fallback.
"""
from collections import defaultdict, deque
from threading import Lock
from time import monotonic, time
import os
import uuid


class RateLimitStore:
    def __init__(self, window_seconds: int = 60, max_keys: int = 20000):
        self.window_seconds = max(1, int(window_seconds))
        self.max_keys = max(100, int(max_keys))
        self._buckets = defaultdict(deque)
        self._lock = Lock()
        self._operations = 0

    def clear(self) -> None:
        with self._lock:
            self._buckets.clear()
            self._operations = 0

    def check(self, key: str, limit: int, now: float | None = None) -> tuple[bool, int, int]:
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


class RedisRateLimitStore:
    """Atomic distributed sliding-window limiter backed by Redis/Valkey."""

    _SCRIPT = """
    local key = KEYS[1]
    local now = tonumber(ARGV[1])
    local window = tonumber(ARGV[2])
    local cap = tonumber(ARGV[3])
    local member = ARGV[4]
    redis.call('ZREMRANGEBYSCORE', key, '-inf', now - window)
    local count = redis.call('ZCARD', key)
    if count >= cap then
      local first = redis.call('ZRANGE', key, 0, 0, 'WITHSCORES')
      local retry = math.max(1, math.ceil((tonumber(first[2]) + window - now) / 1000))
      redis.call('PEXPIRE', key, window)
      return {0, retry, 0}
    end
    redis.call('ZADD', key, now, member)
    redis.call('PEXPIRE', key, window)
    return {1, 0, math.max(0, cap - count - 1)}
    """

    def __init__(self, redis_url: str, window_seconds: int = 60):
        try:
            import redis
        except ImportError as exc:
            raise RuntimeError("REDIS_URL is configured but the redis package is unavailable") from exc
        self.client = redis.Redis.from_url(
            redis_url, decode_responses=True, socket_connect_timeout=2,
            socket_timeout=2, health_check_interval=30,
        )
        self.window_seconds = max(1, int(window_seconds))

    def check(self, key: str, limit: int, now: float | None = None) -> tuple[bool, int, int]:
        # Use wall-clock milliseconds so all app instances share the same score domain.
        current_ms = int((time() if now is None else float(now)) * 1000)
        result = self.client.eval(
            self._SCRIPT, 1, key, current_ms, self.window_seconds * 1000,
            max(1, int(limit)), uuid.uuid4().hex,
        )
        return bool(int(result[0])), int(result[1]), int(result[2])


def create_rate_limit_store(window_seconds: int = 60, max_keys: int = 20000):
    redis_url = os.getenv("REDIS_URL", "").strip()
    if redis_url:
        return RedisRateLimitStore(redis_url, window_seconds=window_seconds)
    return RateLimitStore(window_seconds=window_seconds, max_keys=max_keys)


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
