Caching
=======

Rendering a message can be cached. The library ships a thread-safe in-memory
LRU cache with a per-cache time-to-live.

.. code-block:: python

   from hermes_langlib import InMemoryCache, LocaleManager, load_config

   config = load_config("hermes.toml")
   cache = InMemoryCache(max_size=2048, ttl=300)
   i18n = LocaleManager(config, cache=cache)

   i18n.get("title")  # cache miss, rendered and stored
   i18n.get("title")  # cache hit
   cache.stats
   # {'size': 1, 'hits': 1, 'misses': 1, 'evictions': 0, 'expirations': 0}

Cache keys include the resolved language, the bundle name, the key and the
formatted parameters. Mutations through ``add_translations``,
``add_locale_file`` and ``reload`` clear the cache automatically.

InMemoryCache
-------------

.. code-block:: python

   from hermes_langlib import InMemoryCache

   cache = InMemoryCache(max_size=100, ttl=60)
   cache.set("key", None)       # None is cached correctly
   cache.get("key", "default")  # None
   cache.get_or_set("other", lambda: 42)
   cache.delete("key")
   cache.prune()                # remove expired entries
   cache.clear()                # remove everything and reset statistics

Behaviour:

* expired entries are removed lazily on access and eagerly during eviction;
* when the cache is full, expired entries are evicted first, then the least
  recently used entry;
* ``max_size`` must be positive and ``ttl`` non-negative;
* the clock is injectable for tests: ``InMemoryCache(clock=fake_clock)``.

Decorator
---------

.. code-block:: python

   from hermes_langlib import InMemoryCache, cached

   cache = InMemoryCache(ttl=60)

   @cached(cache)
   def build_report(year: int) -> str:
       ...

   @cached(cache, key_func=lambda user, **_: f"profile:{user.id}")
   def load_profile(user): ...

Results of ``None`` are cached; the decorator uses a private sentinel instead of
comparing against ``None``. The default key is derived from the qualified
function name, positional arguments and sorted keyword arguments.

Singleton and null caches
-------------------------

.. code-block:: python

   from hermes_langlib import NullCache, SingletonCache

   shared = SingletonCache(InMemoryCache, max_size=1024, ttl=120)
   disabled = NullCache()  # never stores anything

``SingletonCache`` creates its underlying cache once. Later constructor calls
return the existing instance and do not reconfigure it.
