import sys
import types

from helpu_services.reliability import (
    RateLimitStore,
    RedisRateLimitStore,
    create_rate_limit_store,
)


def test_factory_uses_local_store_without_redis_url(monkeypatch):
    monkeypatch.delenv("REDIS_URL", raising=False)
    assert isinstance(create_rate_limit_store(), RateLimitStore)
    assert not isinstance(create_rate_limit_store(), RedisRateLimitStore)


def test_redis_store_executes_atomic_sliding_window_script(monkeypatch):
    calls = []

    class FakeRedis:
        @classmethod
        def from_url(cls, url, **kwargs):
            assert url == "redis://localhost:6379/0"
            assert kwargs["socket_timeout"] == 2
            return cls()

        def eval(self, script, key_count, key, now_ms, window_ms, limit, member):
            calls.append((script, key_count, key, now_ms, window_ms, limit, member))
            return [1, 0, 3]

    monkeypatch.setitem(sys.modules, "redis", types.SimpleNamespace(Redis=FakeRedis))
    store = RedisRateLimitStore("redis://localhost:6379/0", window_seconds=90)
    assert store.check("nova:test:account", 4, now=100.0) == (True, 0, 3)
    assert len(calls) == 1
    script, key_count, key, now_ms, window_ms, limit, member = calls[0]
    assert "ZREMRANGEBYSCORE" in script
    assert "ZADD" in script
    assert "ZCARD" in script
    assert key_count == 1
    assert key == "nova:test:account"
    assert now_ms == 100000
    assert window_ms == 90000
    assert limit == 4
    assert member


def test_factory_selects_redis_when_configured(monkeypatch):
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/1")

    class FakeRedis:
        @classmethod
        def from_url(cls, *args, **kwargs):
            return object()

    monkeypatch.setitem(sys.modules, "redis", types.SimpleNamespace(Redis=FakeRedis))
    store = create_rate_limit_store(window_seconds=900)
    assert isinstance(store, RedisRateLimitStore)
    assert store.window_seconds == 900
