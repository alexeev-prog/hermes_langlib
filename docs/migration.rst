Migration from 0.3
==================

Version 0.4 is a rewrite. The public concepts are preserved, but several
behaviours changed intentionally.

Packaging
---------

* Poetry was replaced with PEP 621 metadata, hatchling and uv. ``poetry.lock``
  is gone; ``uv.lock`` is the lock file.
* Minimum Python version is 3.10.
* Runtime dependencies were reduced to ``orjson``, ``PyYAML``, ``tomli``
  (Python 3.10 only) and ``tomli-w``.
* ``deep-translator`` became the optional ``translators`` extra.
* ``requests``, ``rich``, ``isort`` and the ``configparser`` backport were
  removed from runtime dependencies.
* The Nix flake now provides a Python + uv development shell instead of
  poetry2nix packaging.

Import side effects
-------------------

* Importing ``hermes_langlib`` no longer performs a network request to PyPI.
* ``rich.traceback.install(show_locals=True)`` is no longer called on import.
* ``check_for_update()`` still exists but must be called explicitly. It now
  returns :class:`~hermes_langlib.updates.VersionInfo` or ``None`` instead of
  printing and returning ``True``. Version comparison is numeric and handles
  pre-release suffixes.
* The package ships ``py.typed`` and is fully annotated.

Configuration
-------------

* ``load_config`` resolves a relative ``locale_directory`` against the
  configuration file directory, not the process working directory.
* Required keys are validated eagerly and produce
  :class:`~hermes_langlib.exceptions.ConfigError` with the missing names.
* An unknown translator name raises an error instead of silently returning
  ``None``.
* ``Config`` is a frozen dataclass. ``config_file`` may be ``None``.
* INI and XML configs are parsed into mappings; INI dotted keys are expanded.
* YAML uses ``safe_load`` instead of ``FullLoader``.

Locale data and lookup
----------------------

* ``Locale.get_items`` no longer mutates the requested language and returns the
  correct table for structured and flat bundles.
* Dotted paths (``menu.file``) are supported.
* Plural forms use CLDR categories. Legacy regex forms are still supported.
* An explicit ``zero`` form is honoured for zero quantities.
* ``1.0`` is a decimal (``other`` in Russian), while ``1`` is an integer
  (``one``). Numeric strings are accepted.
* Unknown keys are tracked in ``LocaleManager.missing_keys``.
* ``strict=True`` turns missing keys and languages into exceptions.
* ``LocaleManager`` accepts an optional cache and clears it on mutations.
* Fallbacks follow the full chain: region → primary subtag →
  ``fallback_language`` → ``default_language``.

Errors
------

New exception hierarchy rooted at
:class:`~hermes_langlib.exceptions.HermesLangLibError`:

* configuration: ``ConfigError``, ``ConfigFileNotFoundError``,
  ``UnsupportedFormatError``;
* locales: ``LocaleError``, ``InvalidLocaleDataError``,
  ``LanguageNotFoundError``, ``DuplicateLocaleError``,
  ``MissingTranslationError``;
* formatting: ``FormattingError``, ``MissingParameterError``;
* translation: ``TranslationError``, ``TranslatorUnavailableError``,
  ``UnsupportedTranslatorError``.

``ConfigFileNotFoundError`` still subclasses ``FileNotFoundError`` and the
missing-value errors still subclass ``KeyError``.

Caching
-------

* ``InMemoryCache`` is a thread-safe LRU cache with TTL, statistics and proper
  support for cached ``None`` values.
* ``CacheBase.get`` accepts a default; the ``cached`` decorator uses a private
  sentinel.
* ``SingletonCache`` creates its underlying cache only once.
* ``NullCache`` was added.
* ``CacheBase.set`` keeps the optional ``timestamp`` argument for compatibility.

Formatting and localization
---------------------------

* ``format_message`` performs strict interpolation and raises
  ``MissingParameterError`` instead of leaking ``KeyError``.
* New helpers: ``format_number``, ``format_percent``, ``format_date``,
  ``format_datetime``.
* New language negotiation helpers: ``normalize_language_tag``,
  ``parse_accept_language``, ``match_language``, ``negotiate_language``.
* New validation module and CLI: ``validate``, ``stats``, ``missing``,
  ``locales``, ``export``.

Removed or moved
----------------

==================================  ==========================================
0.3                                 0.4
==================================  ==========================================
``hermes_langlib.datasets``         removed (was empty)
``hermes_langlib.utils._patterns``  ``hermes_langlib.utils.patterns``
``LocaleManager._prepare_key``      internal rendering helpers
``rich`` console output             plain text
``poetry`` workflow                 ``uv`` workflow
==================================  ==========================================

Examples
--------

.. code-block:: python
   :caption: 0.3

   from hermes_langlib.storage import load_config
   from hermes_langlib.locales import LocaleManager

   config = load_config("example.toml")
   manager = LocaleManager(config, locales=["default.json"])
   print(manager.get("title", "default", "RU_RU"))

.. code-block:: python
   :caption: 0.4

   from hermes_langlib import LocaleManager, load_config

   manager = LocaleManager(load_config("example.toml"))
   print(manager.get("title", language="ru-RU"))
