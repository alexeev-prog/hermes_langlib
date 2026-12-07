Language negotiation
====================

:mod:`hermes_langlib.negotiation` implements the practical part of BCP-47 and
RFC 4647: tag normalization, ``Accept-Language`` parsing and lookup with a
primary-subtag fallback.

Normalization
-------------

.. code-block:: python

   from hermes_langlib import normalize_language_tag

   normalize_language_tag("ru_ru")       # 'ru-RU'
   normalize_language_tag("EN-us")       # 'en-US'
   normalize_language_tag("zh-hans-cn")  # 'zh-Hans-CN'

Invalid tags raise :class:`ValueError`.

Accept-Language
---------------

.. code-block:: python

   from hermes_langlib import parse_accept_language

   parse_accept_language("ru-RU,ru;q=0.9,en;q=0.8")
   # [('ru-RU', 1.0), ('ru', 0.9), ('en', 0.8)]

The parser skips invalid tags, defaults invalid quality values to ``1.0``,
discards ``q=0`` entries and keeps the original order for equal qualities.

Negotiation
-----------

.. code-block:: python

   from hermes_langlib import negotiate_language

   available = ["ru-RU", "en-US"]
   negotiate_language(available, "en-GB,en;q=0.9")  # 'en-US'
   negotiate_language(available, ["de", "ru"])       # 'ru-RU'
   negotiate_language(available, None, default="en") # 'en-US'
   negotiate_language(available, "de-DE")            # None

The function returns an entry from the ``available`` sequence, preserving its
original spelling, or ``None`` when nothing matches and no default is given.
When ``requested`` is ``None`` the default is used if it matches, otherwise the
first available language is returned.

Matching order for a single tag:

1. exact normalized tag;
2. same primary subtag;
3. ``*`` wildcard — the first available language.

Use it in a web handler:

.. code-block:: python

   language = negotiate_language(i18n.languages, request.headers.get("Accept-Language"))
   if language is not None:
       i18n.set_language(language)
