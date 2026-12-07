Configuration
=============

The :class:`~hermes_langlib.storage.base.Config` dataclass is the single source
of truth for the library. It can be loaded from a file or created in code.

Loading from a file
-------------------

.. code-block:: python

   from hermes_langlib import load_config

   config = load_config("hermes.toml")

Supported formats are JSON, TOML, YAML, INI and XML. The format is detected by
the file extension:

====================  ==========================================
Extension             Parser
====================  ==========================================
``.json``             ``orjson``
``.toml``             ``tomllib`` (``tomli`` on Python 3.10)
``.yaml``, ``.yml``   ``PyYAML`` safe loader
``.ini``              ``configparser`` with interpolation disabled
``.xml``              ``xml.etree.ElementTree``
====================  ==========================================

.. warning::

   XML and INI are convenient for simple configuration but cannot express every
   nested plural structure naturally. Prefer JSON, TOML or YAML for locale
   bundles.

Reading a section
-----------------

Tools often keep configuration under a dedicated table. Use ``section`` to
select it:

.. code-block:: toml
   :caption: pyproject.toml

   [tool.hermes-langlib]
   locale_directory = "locales"
   default_locale_file = "default.json"
   default_language = "ru-RU"

.. code-block:: python

   config = load_config("pyproject.toml", section="tool.hermes-langlib")

Fields
------

.. list-table::
   :header-rows: 1
   :widths: 25 15 60

   * - Field
     - Default
     - Description
   * - ``config_file``
     - ``None``
     - Path the configuration was loaded from.
   * - ``locale_directory``
     - ``"locales"``
     - Directory with locale bundles. Relative paths are resolved against the
       configuration file directory by :func:`load_config`.
   * - ``default_locale_file``
     - ``"default.json"``
     - File name of the default bundle. It is always loaded first.
   * - ``default_language``
     - ``"en"``
     - Language used when no explicit language is requested and as the final
       fallback. It must exist in at least one bundle.
   * - ``translator``
     - ``None``
     - Provider name in a configuration file, a
       :class:`~hermes_langlib.translators.providers.TranslatorProviders`
       member, or any callable implementing the translator protocol.
   * - ``fallback_language``
     - ``None``
     - Optional language tried before ``default_language``.

The dataclass is frozen and validates its fields:

.. code-block:: python

   from pathlib import Path
   from hermes_langlib import Config, TranslatorProviders

   config = Config(
       locale_directory=Path("locales"),
       default_locale_file="default.json",
       default_language="ru-RU",
       translator=TranslatorProviders.google,
       fallback_language="en",
   )

Empty ``default_locale_file``, ``default_language`` or ``fallback_language``
values raise :class:`~hermes_langlib.exceptions.ConfigError`.

Errors
------

* :class:`~hermes_langlib.exceptions.ConfigFileNotFoundError` — the file does
  not exist. It also subclasses :class:`FileNotFoundError`, so legacy
  ``except FileNotFoundError`` blocks keep working.
* :class:`~hermes_langlib.exceptions.UnsupportedFormatError` — unknown
  extension.
* :class:`~hermes_langlib.exceptions.ConfigError` — malformed file, missing
  required key, wrong value type or unknown translator name.

Writing files
-------------

:func:`~hermes_langlib.storage.config_provider.dump_data` writes JSON, TOML and
YAML atomically (a temporary sibling is replaced in one step). It is used by
``hermes-langlib export``:

.. code-block:: python

   from hermes_langlib import dump_data

   dump_data(catalog, "build/catalog.yaml")
