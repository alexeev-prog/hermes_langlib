Locales and bundles
===================

A locale bundle is a file with translations. Two layouts are supported.

Structured bundle
-----------------

A structured bundle declares an index and stores one table per language
variant:

.. code-block:: json

   {
     "locales": {
       "ru": ["ru-RU"],
       "en": ["en-US", "en-GB"]
     },
     "ru": {
       "ru-RU": {
         "title": "Заголовок"
       }
     },
     "en": {
       "en-US": {
         "title": "Title"
       },
       "en-GB": {
         "title": "Title"
       }
     }
   }

The ``locales`` index may also be a flat list:

.. code-block:: json

   {
     "locales": ["ru-RU", "en-US"],
     "ru-RU": {"title": "Заголовок"},
     "en-US": {"title": "Title"}
   }

If a group table contains direct translations and no variant sub-tables, the
same table is used for every variant declared for that group:

.. code-block:: json

   {
     "locales": {"ru": ["ru-RU", "ru-MD"]},
     "ru": {"title": "Заголовок"}
   }

Flat bundle
-----------

A flat bundle contains translations for exactly one language:

.. code-block:: json
   :caption: locales/fr.json

   {
     "title": "Titre",
     "greeting": "Bonjour, {name} !"
   }

The language is inferred from the file stem (``fr``). For the default bundle,
``config.default_language`` is used instead. Flat bundles match by primary
subtag, so ``fr-CA`` resolves to the ``fr`` table.

Loading bundles
---------------

The default bundle is always loaded first. Additional files are passed to the
manager:

.. code-block:: python

   from hermes_langlib import LocaleManager, load_config

   config = load_config("hermes.toml")
   i18n = LocaleManager(config, locales=["fr.json", "de.json"])

Bundles are identified by their file stem (``short_name``). Loading the same
path twice is a no-op; loading two different files with the same stem raises
:class:`~hermes_langlib.exceptions.DuplicateLocaleError`.

Runtime changes
---------------

.. code-block:: python

   i18n.add_locale_file("es.json")             # load another bundle
   i18n.add_translations("ru-RU", {"bye": "Пока"})
   i18n.add_translations("ru-RU", {"bye": "Пока!"}, replace=True)
   i18n.reload()                                # re-read every file from disk

Adding translations and reloading invalidate the optional message cache and the
compiled phrase patterns.

Language resolution
-------------------

When a message is requested, the manager builds a fallback chain:

1. the normalised requested tag (``ru-RU``);
2. its primary subtag (``ru``);
3. ``config.fallback_language`` and its primary subtag;
4. ``config.default_language``.

For each candidate, an exact table is preferred, then any available table with
the same primary subtag. This means ``de-DE`` can fall back to ``en-US`` when
``fallback_language = "en"`` is configured.

.. code-block:: python

   i18n.get("title")                     # default language
   i18n.get("title", language="en-GB")   # explicit language
   i18n.get("title", language="de")      # fallback chain

Setting the active language is stricter: :meth:`LocaleManager.set_language`
only accepts a language that is actually present (or its primary subtag). It
raises :class:`~hermes_langlib.exceptions.LanguageNotFoundError` otherwise.

.. code-block:: python

   i18n.set_language("en")      # active language is now en-US
   with i18n.use_language("ru"):
       print(i18n.get("title"))
   print(i18n.current_language) # en-US again

Inspecting the catalog
----------------------

.. code-block:: python

   i18n.languages          # ['en-US', 'ru-RU']
   i18n.current_language   # 'ru-RU'
   i18n.catalog()          # deep copy of {language: table}
   "title" in i18n         # True
   len(i18n)               # number of languages

Bundles are parsed with :class:`~hermes_langlib.storage.locale_store.LocaleStorage`.
Malformed files raise :class:`~hermes_langlib.exceptions.InvalidLocaleDataError`.
