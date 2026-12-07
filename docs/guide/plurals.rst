Plurals
=======

Plural messages are mappings with a ``plural`` key naming the quantity
parameter:

.. code-block:: json

   {
     "mails": {
       "plural": "count",
       "zero": "У вас нет писем",
       "one": "У вас {count} письмо",
       "few": "У вас {count} письма",
       "many": "У вас {count} писем",
       "other": "У вас {count} письма"
     }
   }

.. code-block:: python

   i18n.get("mails", count=0)  # У вас нет писем
   i18n.get("mails", count=1)  # У вас 1 письмо
   i18n.get("mails", count=2)  # У вас 2 письма
   i18n.get("mails", count=5)  # У вас 5 писем

Selection order
---------------

1. An explicit ``zero`` form when the quantity is zero. This is an override for
   languages whose CLDR rules have no ``zero`` category (Russian, English, …).
2. The CLDR category for the language.
3. Legacy regex keys in declaration order.
4. The ``other`` form.

If nothing matches, the key is treated as missing.

CLDR categories
---------------

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - Language
     - Categories
   * - ``ru``, ``uk``, ``be``
     - ``one`` (1, 21, 31…), ``few`` (2–4, 22–24…), ``many`` (0, 5–20…),
       ``other`` (fractions)
   * - ``pl``
     - ``one``, ``few`` (2–4, 22–24…), ``many``, ``other``
   * - ``cs``, ``sk``
     - ``one``, ``few`` (2–4), ``other``
   * - ``en``, ``de``, ``es``, ``fr``, ``it``, ``nl``, ``pt``, ``tr``, …
     - ``one``, ``other`` (French treats 0 as ``one``)
   * - ``ar``
     - ``zero``, ``one``, ``two``, ``few``, ``many``, ``other``
   * - ``he``
     - ``one``, ``two``, ``many``, ``other``
   * - ``ro``
     - ``one``, ``few``, ``other``
   * - ``ja``, ``zh``, ``ko``, ``th``, ``vi``, ``id``
     - ``other`` only

The exact rules live in :mod:`hermes_langlib.plurals`; unknown languages use the
English ``one``/``other`` rule.

.. note::

   Plurals are quantity-based only. Ordinals (1st, 2nd) are not modeled.

Numbers and floats
------------------

Follows CLDR operand semantics: ``1`` is ``one`` in Russian, while ``1.0``
has a visible fractional digit and is ``other``. Numeric strings are accepted:
``count="1"`` is treated as an integer, ``count="1.0"`` as a decimal.

Legacy regex forms
------------------

Bundles written for 0.3 keep working:

.. code-block:: json

   {
     "mails": {
       "plural": "count",
       "^0$": "Нет писем",
       "11": "Одиннадцать писем",
       "1$|1$": "Одно письмо",
       "^(2|3|4)$|(2|3|4)$": "Несколько писем",
       "other": "Много писем"
     }
   }

Patterns are matched with :func:`re.search` in declaration order after the CLDR
category lookup fails. Invalid regex patterns and non-string forms are ignored
at render time and reported by ``hermes-langlib validate``.

Programmatic API
----------------

.. code-block:: python

   from hermes_langlib import plural_category, select_plural_form

   plural_category(2, "ru")                 # 'few'
   select_plural_form({"one": "a", "other": "b"}, 2, "ru")  # 'b'
