Quickstart
==========

Project layout
--------------

.. code-block:: text

   project/
   ├── hermes.toml
   └── locales/
       └── default.json

Configuration
-------------

.. code-block:: toml
   :caption: hermes.toml

   locale_directory = "locales"
   default_locale_file = "default.json"
   default_language = "ru-RU"
   fallback_language = "en"
   translator = "google"   # optional, requires the translators extra

Locale bundle
-------------

.. code-block:: json
   :caption: locales/default.json

   {
     "locales": {
       "ru": ["ru-RU"],
       "en": ["en-US"]
     },
     "ru": {
       "ru-RU": {
         "title": "Библиотека для интернационализации",
         "greeting": "Привет, {name}!",
         "mails": {
           "plural": "count",
           "zero": "У вас нет писем",
           "one": "У вас {count} письмо",
           "few": "У вас {count} письма",
           "many": "У вас {count} писем",
           "other": "У вас {count} письма"
         }
       }
     },
     "en": {
       "en-US": {
         "title": "Internationalization library",
         "greeting": "Hello, {name}!",
         "mails": {
           "plural": "count",
           "one": "You have {count} mail",
           "other": "You have {count} mails"
         }
       }
     }
   }

Usage
-----

.. code-block:: python

   from hermes_langlib import LocaleManager, load_config

   config = load_config("hermes.toml")
   i18n = LocaleManager(config)

   print(i18n.get("title"))
   # Библиотека для интернационализации

   print(i18n.get("greeting", name="Мир"))
   # Привет, Мир!

   print(i18n.get("mails", count=0))
   # У вас нет писем

   print(i18n.get("mails", count=2))
   # У вас 2 письма

   i18n.set_language("en")
   print(i18n.get("greeting", name="Ada"))
   # Hello, Ada!

Relative paths
--------------

``locale_directory`` is resolved against the directory of the configuration
file, not the current working directory. The example above therefore works no
matter where the process was started.

Next steps
----------

* :doc:`guide/configuration` — all configuration fields and formats.
* :doc:`guide/plurals` — CLDR categories and legacy regex forms.
* :doc:`guide/cli` — validate catalogs in CI.
