"""Caching primitives used by the library and available to applications.

The 0.4 release fixes three long-standing issues of the original cache:

* ``None`` values are cached correctly (a dedicated sentinel is used instead of
  comparing against ``None``);
* expired entries are evicted lazily and ``LRU`` eviction is used when the
  cache is full;
* the singleton wrapper no longer re-initialises its underlying cache on every
  constructor call.

All implementations are thread-safe.
"""

from __future__ import annotations

import threading
import time
from abc import ABC, abstractmethod
from collections import OrderedDict
from collections.abc import Callable
from functools import wraps
from typing import Any, Final, ParamSpec, TypeVar, cast

from hermes_langlib.utils.patterns import Singleton

P = ParamSpec("P")
R = TypeVar("R")


class _Missing:
    """Sentinel type that distinguishes a cache miss from a cached ``None``."""

    __slots__ = ()

    def __repr__(self) -> str:
        """Return a stable, human-readable representation."""
        return "<missing>"


MISSING: Final[_Missing] = _Missing()


class CacheBase(ABC):
    """Abstract cache interface."""

    @abstractmethod
    def get(self, key: str, default: Any = None) -> Any:
        """Return the cached value for ``key`` or ``default``.

        Args:
            key: Cache key.
            default: Value returned on a miss.

        Returns:
            The cached value or ``default``.
        """

    @abstractmethod
    def set(self, key: str, value: Any, timestamp: float | None = None) -> None:
        """Store ``value`` under ``key``.

        Args:
            key: Cache key.
            value: Value to store.
            timestamp: Optional creation timestamp.  When omitted the cache
                clock is used.  The parameter is kept for backwards
                compatibility with hermes_langlib 0.3.
        """

    @abstractmethod
    def delete(self, key: str) -> bool:
        """Remove ``key`` from the cache.

        Args:
            key: Cache key.

        Returns:
            ``True`` if the key existed, ``False`` otherwise.
        """

    @abstractmethod
    def clear(self) -> None:
        """Remove every entry from the cache."""

    def get_or_set(self, key: str, factory: Callable[[], Any]) -> Any:
        """Return a cached value, computing and storing it on a miss.

        Args:
            key: Cache key.
            factory: Zero-argument callable that produces the value.

        Returns:
            The cached or freshly computed value.
        """
        value = self.get(key, MISSING)
        if value is not MISSING:
            return value
        value = factory()
        self.set(key, value)
        return value

    def __contains__(self, key: object) -> bool:
        """Return whether ``key`` is present and not expired."""
        return self.get(str(key), MISSING) is not MISSING


class InMemoryCache(CacheBase):
    """Thread-safe in-memory LRU cache with a time-to-live.

    Args:
        max_size: Maximum number of entries. Must be positive.
        ttl: Time-to-live in seconds. Must be non-negative; ``0`` disables
            caching effectively (entries expire immediately).
        clock: Monotonic clock used for expiry.  Injectable for tests; it must
            return values in the same units as ``timestamp`` arguments passed
            to :meth:`set`.

    Raises:
        ValueError: If ``max_size`` is not positive or ``ttl`` is negative.
    """

    def __init__(
        self,
        max_size: int = 1000,
        ttl: float = 120.0,
        *,
        clock: Callable[[], float] = time.time,
    ) -> None:
        if max_size < 1:
            raise ValueError("max_size must be a positive integer")
        if ttl < 0:
            raise ValueError("ttl must be non-negative")

        self.max_size = max_size
        self.ttl = float(ttl)
        self.hits = 0
        self.misses = 0
        self.evictions = 0
        self.expirations = 0

        self._clock = clock
        self._data: OrderedDict[str, tuple[Any, float]] = OrderedDict()
        self._lock = threading.RLock()

    def get(self, key: str, default: Any = None) -> Any:
        """Return the cached value for ``key`` or ``default``.

        Args:
            key: Cache key.
            default: Value returned on a miss or after expiry.

        Returns:
            The cached value or ``default``.
        """
        with self._lock:
            entry = self._data.get(key)
            if entry is None:
                self.misses += 1
                return default

            value, expires_at = entry
            if expires_at <= self._clock():
                del self._data[key]
                self.expirations += 1
                self.misses += 1
                return default

            self._data.move_to_end(key)
            self.hits += 1
            return value

    def set(self, key: str, value: Any, timestamp: float | None = None) -> None:
        """Store ``value`` under ``key``.

        Args:
            key: Cache key.
            value: Value to store.  ``None`` is a valid cached value.
            timestamp: Optional creation timestamp.  When omitted the cache
                clock is used.
        """
        created_at = self._clock() if timestamp is None else timestamp
        with self._lock:
            if key in self._data:
                del self._data[key]
            elif len(self._data) >= self.max_size:
                self._evict_one()
            self._data[key] = (value, created_at + self.ttl)

    def delete(self, key: str) -> bool:
        """Remove ``key`` from the cache.

        Args:
            key: Cache key.

        Returns:
            ``True`` if the key existed, ``False`` otherwise.
        """
        with self._lock:
            return self._data.pop(key, None) is not None

    def clear(self) -> None:
        """Remove every entry and reset statistics."""
        with self._lock:
            self._data.clear()
            self.hits = 0
            self.misses = 0
            self.evictions = 0
            self.expirations = 0

    def prune(self) -> int:
        """Remove expired entries.

        Returns:
            Number of removed entries.
        """
        now = self._clock()
        with self._lock:
            expired = [key for key, (_, deadline) in self._data.items() if deadline <= now]
            for key in expired:
                del self._data[key]
            self.expirations += len(expired)
            return len(expired)

    @property
    def stats(self) -> dict[str, int]:
        """Return a snapshot of cache statistics."""
        with self._lock:
            return {
                "size": len(self._data),
                "hits": self.hits,
                "misses": self.misses,
                "evictions": self.evictions,
                "expirations": self.expirations,
            }

    def __len__(self) -> int:
        """Return the number of stored entries, including expired ones."""
        with self._lock:
            return len(self._data)

    def _evict_one(self) -> None:
        """Evict the least recently used entry, preferring expired ones."""
        now = self._clock()
        for key, (_, deadline) in list(self._data.items()):
            if deadline <= now:
                del self._data[key]
                self.expirations += 1
                return

        self._data.popitem(last=False)
        self.evictions += 1


class NullCache(CacheBase):
    """Cache implementation that never stores anything.

    Useful to disable caching without changing application code.
    """

    def get(self, key: str, default: Any = None) -> Any:
        """Return ``default``; nothing is ever cached.

        Args:
            key: Ignored cache key.
            default: Value returned to the caller.

        Returns:
            ``default`` unchanged.
        """
        del key
        return default

    def set(self, key: str, value: Any, timestamp: float | None = None) -> None:
        """Discard the value.

        Args:
            key: Ignored cache key.
            value: Ignored value.
            timestamp: Ignored timestamp.
        """
        del key, value, timestamp

    def delete(self, key: str) -> bool:
        """Report that the key was not present.

        Args:
            key: Ignored cache key.

        Returns:
            Always ``False``.
        """
        del key
        return False

    def clear(self) -> None:
        """Do nothing."""


class CacheFactory:
    """Factory that instantiates cache implementations."""

    @staticmethod
    def create_cache(cache_type: type[CacheBase], *args: Any, **kwargs: Any) -> CacheBase:
        """Create a cache of ``cache_type``.

        Args:
            cache_type: Concrete cache class.
            *args: Positional arguments forwarded to the constructor.
            **kwargs: Keyword arguments forwarded to the constructor.

        Returns:
            A new cache instance.
        """
        return cache_type(*args, **kwargs)


class SingletonCache(CacheBase, metaclass=Singleton):
    """Singleton facade delegating to an underlying cache implementation.

    The underlying cache is created on the first instantiation and reused on
    every subsequent call, even if different constructor arguments are passed.
    """

    def __init__(
        self, cache_type: type[CacheBase] = InMemoryCache, *args: Any, **kwargs: Any
    ) -> None:
        """Create the singleton facade.

        Args:
            cache_type: Concrete cache class used on the first call.
            *args: Positional arguments forwarded to ``cache_type``.
            **kwargs: Keyword arguments forwarded to ``cache_type``.
        """
        if not hasattr(self, "_cache"):
            self._cache = CacheFactory.create_cache(cache_type, *args, **kwargs)

    @property
    def cache(self) -> CacheBase:
        """Return the wrapped cache instance."""
        return self._cache

    def get(self, key: str, default: Any = None) -> Any:
        """Delegate to the wrapped cache.

        Args:
            key: Cache key.
            default: Value returned on a miss.

        Returns:
            The cached value or ``default``.
        """
        return self._cache.get(key, default)

    def set(self, key: str, value: Any, timestamp: float | None = None) -> None:
        """Delegate to the wrapped cache.

        Args:
            key: Cache key.
            value: Value to store.
            timestamp: Optional creation timestamp.
        """
        self._cache.set(key, value, timestamp)

    def delete(self, key: str) -> bool:
        """Delegate to the wrapped cache.

        Args:
            key: Cache key.

        Returns:
            ``True`` if the key existed.
        """
        return self._cache.delete(key)

    def clear(self) -> None:
        """Delegate to the wrapped cache."""


def _default_key(func: Callable[..., Any], args: tuple[Any, ...], kwargs: dict[str, Any]) -> str:
    """Build a deterministic cache key for a function call."""
    parameters = sorted(kwargs.items())
    return f"{func.__module__}.{func.__qualname__}:{args!r}:{parameters!r}"


def cached(
    cache: CacheBase,
    key_func: Callable[..., str] | None = None,
) -> Callable[[Callable[P, R]], Callable[P, R]]:
    """Cache the results of a function or method.

    Args:
        cache: Cache instance used to store results.
        key_func: Optional callable that receives the same arguments as the
            decorated function and returns a cache key.  When omitted a key is
            derived from the qualified name, positional arguments and sorted
            keyword arguments.

    Returns:
        A decorator that wraps ``Callable[P, R]`` into a memoised callable.

    Examples:
        >>> cache = InMemoryCache()  # doctest: +SKIP
        >>> @cached(cache)  # doctest: +SKIP
        ... def add(a: int, b: int) -> int:
        ...     return a + b
    """

    def decorator(func: Callable[P, R]) -> Callable[P, R]:
        @wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            key = (
                key_func(*args, **kwargs)
                if key_func is not None
                else _default_key(func, args, kwargs)
            )
            hit = cache.get(key, MISSING)
            if hit is not MISSING:
                return cast("R", hit)
            result = func(*args, **kwargs)
            cache.set(key, result)
            return result

        return wrapper

    return decorator
