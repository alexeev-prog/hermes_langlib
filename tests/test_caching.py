"""Cache implementation tests."""

from __future__ import annotations

import pytest
from hermes_langlib.caching import (
    MISSING,
    CacheFactory,
    InMemoryCache,
    NullCache,
    SingletonCache,
    cached,
)


class FakeClock:
    """Controllable clock for expiry tests."""

    def __init__(self) -> None:
        self.now = 100.0

    def __call__(self) -> float:
        return self.now


def test_missing_sentinel_repr() -> None:
    assert repr(MISSING) == "<missing>"


def test_singleton_cache_reinitialisation_is_ignored() -> None:
    first = SingletonCache(InMemoryCache)
    SingletonCache.__init__(first, NullCache)
    assert isinstance(first.cache, InMemoryCache)


def test_invalid_constructor_arguments() -> None:
    with pytest.raises(ValueError, match="max_size"):
        InMemoryCache(max_size=0)
    with pytest.raises(ValueError, match="ttl"):
        InMemoryCache(ttl=-1)


def test_set_get_and_stats() -> None:
    cache = InMemoryCache(ttl=10)
    assert cache.get("missing") is None
    cache.set("key", "value")
    assert cache.get("key") == "value"
    assert cache.stats["hits"] == 1
    assert cache.stats["misses"] == 1


def test_none_is_cached() -> None:
    cache = InMemoryCache(ttl=10)
    cache.set("none", None)
    assert cache.get("none", MISSING) is None
    assert cache.get("none") is None


def test_expiry_and_default() -> None:
    clock = FakeClock()
    cache = InMemoryCache(ttl=5, clock=clock)
    cache.set("key", "value")
    clock.now += 6
    assert cache.get("key", "fallback") == "fallback"
    assert cache.stats["expirations"] == 1
    assert len(cache) == 0


def test_set_with_old_timestamp_expires() -> None:
    clock = FakeClock()
    cache = InMemoryCache(ttl=5, clock=clock)
    cache.set("key", "value", timestamp=clock.now - 10)
    assert cache.get("key") is None


def test_lru_eviction() -> None:
    cache = InMemoryCache(max_size=2, ttl=100)
    cache.set("a", 1)
    cache.set("b", 2)
    assert cache.get("a") == 1
    cache.set("c", 3)
    assert cache.get("b") is None
    assert cache.get("a") == 1
    assert cache.get("c") == 3
    assert cache.stats["evictions"] == 1


def test_update_existing_key_does_not_evict() -> None:
    cache = InMemoryCache(max_size=1, ttl=100)
    cache.set("a", 1)
    cache.set("a", 2)
    assert cache.get("a") == 2
    assert cache.stats["evictions"] == 0


def test_eviction_prefers_expired_entries() -> None:
    clock = FakeClock()
    cache = InMemoryCache(max_size=2, ttl=5, clock=clock)
    cache.set("old", 1)
    clock.now += 10
    cache.set("fresh", 2)
    cache.set("newest", 3)
    assert cache.get("fresh") == 2
    assert cache.stats["evictions"] == 0
    assert cache.stats["expirations"] >= 1


def test_delete_and_contains() -> None:
    cache = InMemoryCache(ttl=100)
    cache.set("key", 1)
    assert "key" in cache
    assert cache.delete("key") is True
    assert cache.delete("key") is False
    assert "key" not in cache


def test_clear_and_len() -> None:
    cache = InMemoryCache(ttl=100)
    cache.set("a", 1)
    cache.set("b", 2)
    assert len(cache) == 2
    cache.get("a")
    cache.get("missing")
    cache.clear()
    assert len(cache) == 0
    assert cache.stats == {
        "size": 0,
        "hits": 0,
        "misses": 0,
        "evictions": 0,
        "expirations": 0,
    }


def test_prune() -> None:
    clock = FakeClock()
    cache = InMemoryCache(ttl=5, clock=clock)
    cache.set("a", 1)
    cache.set("b", 2)
    clock.now += 10
    assert cache.prune() == 2
    assert cache.prune() == 0


def test_get_or_set() -> None:
    cache = InMemoryCache(ttl=100)
    calls = 0

    def factory() -> str:
        nonlocal calls
        calls += 1
        return "value"

    assert cache.get_or_set("key", factory) == "value"
    assert cache.get_or_set("key", factory) == "value"
    assert calls == 1


def test_null_cache() -> None:
    cache = NullCache()
    cache.set("key", "value")
    assert cache.get("key", "default") == "default"
    assert "key" not in cache
    assert cache.delete("key") is False
    cache.clear()


def test_cache_factory() -> None:
    cache = CacheFactory.create_cache(InMemoryCache, max_size=5, ttl=1)
    assert isinstance(cache, InMemoryCache)
    assert cache.max_size == 5


def test_singleton_cache_returns_same_instance() -> None:
    first = SingletonCache(InMemoryCache, max_size=2)
    second = SingletonCache(NullCache)
    assert first is second
    first.set("key", "value")
    assert second.get("key") == "value"
    assert isinstance(second.cache, InMemoryCache)
    assert second.delete("key") is True
    second.clear()


def test_cached_function() -> None:
    cache = InMemoryCache(ttl=100)
    calls = 0

    @cached(cache)
    def compute(value: int) -> int:
        nonlocal calls
        calls += 1
        return value * 2

    assert compute(2) == 4
    assert compute(2) == 4
    assert calls == 1
    assert compute(3) == 6
    assert calls == 2


def test_cached_none_result() -> None:
    cache = InMemoryCache(ttl=100)
    calls = 0

    @cached(cache)
    def compute() -> None:
        nonlocal calls
        calls += 1

    compute()
    compute()
    assert calls == 1


def test_cached_with_key_func_and_kwargs() -> None:
    cache = InMemoryCache(ttl=100)
    calls = 0

    @cached(cache, key_func=lambda value, **_: str(value))
    def compute(value: int, *, scale: int = 1) -> int:
        nonlocal calls
        calls += 1
        return value * scale

    assert compute(2, scale=1) == 2
    assert compute(2, scale=5) == 2
    assert calls == 1


def test_cached_default_key_is_order_independent() -> None:
    cache = InMemoryCache(ttl=100)
    calls = 0

    @cached(cache)
    def compute(**kwargs: int) -> int:
        nonlocal calls
        calls += 1
        return sum(kwargs.values())

    assert compute(a=1, b=2) == 3
    assert compute(b=2, a=1) == 3
    assert calls == 1
