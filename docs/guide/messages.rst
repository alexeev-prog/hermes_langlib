Messages
========

:meth:`LocaleManager.get <hermes_langlib.locales.manager.LocaleManager.get>`
is the main lookup API.

Basic lookup
------------

.. code-block:: python

   i18n.get("title")
   i18n.get("title", language="en-US")
   i18n.get("title", locale_name="default")

* ``language`` overrides the active language for one call.
* ``locale_name`` restricts the lookup to one bundle (usually unnecessary).
* Unknown keys return the key unchanged unless ``strict=True`` is set on the
  manager.

Dotted paths
------------

Nested mappings are addressable with dots:

.. code-block:: json

   {
     "menu": {
       "file": "Файл",
       "edit": {"undo": "Отменить"}
     }
   }

.. code-block:: python

   i18n.get("menu.file")      # Файл
   i18n.get("menu.edit.undo") # Отменить

Interpolation
-------------

Messages use :meth:`str.format` syntax. Formatting is strict: every named
placeholder must be supplied.

.. code-block:: python

   i18n.get("greeting", name="Мир")   # Привет, Мир!
   i18n.get("price", value=12.5, currency="EUR")

Missing placeholders raise :class:`~hermes_langlib.exceptions.MissingParameterError`
(which is also a :class:`KeyError`):

.. code-block:: python

   i18n.get("greeting")
   # MissingParameterError: Missing required parameter: 'name'

Invalid templates, positional fields (``{}``) and broken format specs raise
:class:`~hermes_langlib.exceptions.FormattingError`.

Literal braces must be doubled: ``{{`` and ``}}``.

Sentence templates
------------------

For compatibility with hermes_langlib 0.3, known keys inside a sentence are
replaced by their translations before formatting:

.. code-block:: python

   i18n.get("title - {version}", version="0.4.0")
   # Библиотека для интернационализации - 0.4.0

This also powers punctuation handling:

.. code-block:: python

   i18n.get("mails.", count=1)
   # У вас 1 письмо.

Substitution is single-pass, uses word boundaries and prefers the longest key.

Strict mode
-----------

.. code-block:: python

   strict = LocaleManager(config, strict=True)
   strict.get("missing")
   # MissingTranslationError

In strict mode an invalid language tag or an unavailable locale bundle raises
:class:`~hermes_langlib.exceptions.LanguageNotFoundError`, and a missing key
raises :class:`~hermes_langlib.exceptions.MissingTranslationError`. A valid but
absent language still follows the normal fallback chain. Sentence templates
that successfully substitute at least one key are not considered missing.

Missing-key statistics
----------------------

Non-strict mode records failed lookups:

.. code-block:: python

   i18n.get("not.translated")
   i18n.missing_keys
   # frozenset({('ru-RU', 'not.translated')})
   i18n.clear_missing()

The CLI uses this data in the ``missing`` command, but the manager exposes it
to applications as well.

Unsupported values
------------------

A translation value must be a string or a plural mapping. Anything else raises
:class:`~hermes_langlib.exceptions.FormattingError`; run
``hermes-langlib validate`` to catch such values before deployment.
