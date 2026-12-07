Locale-aware formatting
=======================

The :mod:`hermes_langlib.l10n` module formats numbers, percents and dates without
pulling in Babel. It covers common conventions and falls back to English for
unknown languages.

Numbers
-------

.. code-block:: python

   from hermes_langlib import format_number

   format_number(1234567.5, "ru")                  # 1 234 567,5
   format_number(1234.5, "en", decimals=2)         # 1,234.50
   format_number(1234.5, "de")                     # 1.234,5
   format_number(1234.5, "fr")                     # 1 234,5 (narrow NBSP)
   format_number(1234, "en", grouping=False)       # 1234

Grouping separators are locale-specific; Russian, French, Polish and several
other languages use non-breaking spaces. The result is plain text, suitable for
HTML and terminals.

Arguments:

* ``decimals`` — number of fractional digits; omitted means "do not round".
* ``grouping`` — insert thousands separators (default ``True``).
* Values may be ``int``, ``float`` or :class:`decimal.Decimal`.

Percents
--------

.. code-block:: python

   from hermes_langlib import format_percent

   format_percent(0.125, "ru", decimals=1)  # 12,5 %
   format_percent(0.125, "en", decimals=1)  # 12.5%
   format_percent(1, "de")                  # 100 %

Russian, German, French and several other locales place a non-breaking space
before the percent sign.

Dates
-----

.. code-block:: python

   from datetime import date, datetime
   from hermes_langlib import format_date, format_datetime

   format_date(date(2026, 12, 7), "ru")                 # 07.12.2026
   format_date(date(2026, 12, 7), "en")                 # 12/07/2026
   format_date(date(2026, 12, 7), "ru", style="long")   # 7 декабря 2026
   format_date(date(2026, 12, 7), "en", style="long")   # December 7, 2026

   format_datetime(datetime(2026, 12, 7, 14, 5), "en")  # 12/07/2026, 02:05 PM
   format_datetime(datetime(2026, 12, 7, 14, 5), "ru")  # 07.12.2026 14:05

* ``style="short"`` — numeric date.
* ``style="long"`` — month name (Russian uses the genitive form).
* English uses a 12-hour clock with AM/PM; other languages use 24 hours.
* ``seconds=True`` adds seconds.
* Timezone-aware values are rendered in their own timezone; no conversion is
  performed.

Limitations
-----------

The built-in number and percent tables cover Russian, English, German, French,
Spanish, Italian, Portuguese, Ukrainian, Dutch, Swedish, Danish, Norwegian,
Finnish, Polish, Czech, Slovak, Turkish, Arabic, Hebrew, Hindi, Japanese,
Chinese and Korean. Date month names are available for Russian, English,
German, French, Spanish, Italian, Portuguese and Ukrainian; unknown languages
use the English layout. For full CLDR coverage, currency formatting and
timezone conversion, combine hermes_langlib with Babel or with the locale
provider of your platform.
