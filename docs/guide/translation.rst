Translation
===========

Automatic translation is optional. Importing hermes_langlib never imports
``deep-translator`` and never accesses the network.

Installation
------------

.. code-block:: console

   $ uv add "hermes_langlib[translators]"

Configuring a provider
----------------------

.. code-block:: toml
   :caption: hermes.toml

   translator = "google"

.. code-block:: python

   from hermes_langlib import LocaleManager, load_config

   i18n = LocaleManager(load_config("hermes.toml"))
   i18n.translate("You have three new mails", "en", "ru")
   # переведённый текст; результат форматируется как обычное сообщение

``language_from="auto"`` lets the backend detect the source language.
``language_to`` defaults to the active language.

Supported names
---------------

``google``, ``chatgpt``, ``microsoft``, ``pons``, ``linguee``, ``mymemory``,
``yandex``, ``papago``, ``deepl``, ``qcri``.

They are exposed as :class:`~hermes_langlib.translators.providers.TranslatorProviders`:

.. code-block:: python

   from hermes_langlib import TranslatorProviders

   TranslatorProviders.from_name("GOOGLE") is TranslatorProviders.google
   # True

Custom backend
--------------

Any callable with the signature ``(source, target, phrase) -> str`` works:

.. code-block:: python

   from dataclasses import replace

   def my_backend(source: str, target: str, phrase: str) -> str:
       return internal_service.translate(source, target, phrase)

   config = replace(config, translator=my_backend)
   i18n = LocaleManager(config)

This is also the recommended approach in tests: no network, deterministic
results.

Errors
------

* :class:`~hermes_langlib.exceptions.TranslatorUnavailableError` — no backend
  configured, the extra is not installed, or the provider name is invalid.
* :class:`~hermes_langlib.exceptions.TranslationError` — the backend raised or
  returned a non-string value.

Both derive from :class:`~hermes_langlib.exceptions.HermesLangLibError`. The
wrapped exception is available through ``__cause__``.

Caching translations
--------------------

Use :func:`~hermes_langlib.caching.cached` around your backend if the provider
charges per request:

.. code-block:: python

   from hermes_langlib import InMemoryCache, cached

   cache = InMemoryCache(max_size=1000, ttl=3600)

   @cached(cache, key_func=lambda source, target, phrase: f"{source}:{target}:{phrase}")
   def translate(source: str, target: str, phrase: str) -> str:
       return provider(source, target, phrase)
