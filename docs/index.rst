hermes_langlib
==============

Fast, lightweight and high-load oriented internationalization (i18n) and
localization (l10n) toolkit for Python.

.. rubric:: Key features

* Locale bundles in JSON, TOML, YAML, INI and XML, structured or flat.
* CLDR-inspired plural rules for 29 languages, plus explicit ``zero``.
* Strict ``str.format`` interpolation with actionable errors.
* Dotted key lookup and legacy sentence templates.
* Language negotiation for ``Accept-Language`` headers.
* Locale-aware numbers, percents, dates and times without Babel.
* Optional lazy translation backends (``deep-translator`` extra).
* Thread-safe LRU + TTL cache with correct ``None`` handling.
* Catalog validation and a CI-friendly command-line interface.
* Full type hints, ``py.typed``, 100% branch coverage, mypy ``--strict``.

.. code-block:: python

   from hermes_langlib import LocaleManager, load_config

   config = load_config("hermes.toml")
   i18n = LocaleManager(config)

   print(i18n.get("greeting", name="Ada"))
   print(i18n.get("mails", count=5))
   i18n.set_language("en")

The library never performs network requests as an import side effect.

.. toctree::
   :maxdepth: 2
   :caption: Getting started

   installation
   quickstart

.. toctree::
   :maxdepth: 2
   :caption: Guide

   guide/configuration
   guide/locales
   guide/messages
   guide/plurals
   guide/formatting
   guide/negotiation
   guide/caching
   guide/translation
   guide/validation
   guide/cli

.. toctree::
   :maxdepth: 2
   :caption: Reference

   api
   migration
   contributing

Indices and tables
------------------

* :ref:`genindex`
* :ref:`search`

* `Changelog <https://github.com/alexeev-prog/hermes_langlib/blob/main/CHANGELOG.md>`_
* `Source code <https://github.com/alexeev-prog/hermes_langlib>`_
