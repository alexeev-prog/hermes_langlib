Validation
==========

:func:`hermes_langlib.validation.validate_catalog` checks a merged catalog
without constructing a manager. The CLI builds on the same function.

.. code-block:: python

   from hermes_langlib import LocaleManager, load_config, validate_catalog

   i18n = LocaleManager(load_config("hermes.toml"))
   issues = validate_catalog(i18n.catalog(), reference_language="ru-RU")

   for issue in issues:
       print(issue)
   # error: missing-translation [en-US] title: Key is missing in this language

Issue codes
-----------

.. list-table::
   :header-rows: 1
   :widths: 28 12 60

   * - Code
     - Severity
     - Meaning
   * - ``empty-catalog``
     - error
     - No languages were supplied.
   * - ``invalid-language``
     - error
     - A language tag is not a valid BCP-47-like tag.
   * - ``duplicate-language``
     - error
     - Two keys normalise to the same language.
   * - ``missing-reference``
     - error
     - The reference language is absent.
   * - ``missing-translation``
     - error
     - A key from the reference language is missing.
   * - ``extra-key``
     - warning
     - A key is absent from the reference language.
   * - ``invalid-value``
     - error
     - A value is neither a string nor a plural mapping, or a plural form has
       the wrong type.
   * - ``invalid-plural``
     - error
     - ``plural`` is missing, empty or not a string.
   * - ``missing-other``
     - warning
     - A plural mapping has no ``other`` fallback.
   * - ``invalid-regex``
     - error
     - A legacy plural pattern does not compile.
   * - ``invalid-template``
     - error
     - A message contains a broken format string.
   * - ``placeholder-mismatch``
     - error
     - Placeholders differ from the reference language.
   * - ``empty-value``
     - warning
     - A string value is empty or whitespace-only.

Results are sorted by language, key and code. The function does not mutate the
catalog.

Reference language
------------------

When ``reference_language`` is omitted, the first catalog entry is used.
Pass an explicit reference in CI to keep the baseline stable:

.. code-block:: python

   issues = validate_catalog(catalog, reference_language="en-US")

Interpreting severity
---------------------

Missing translations, malformed values and placeholder mismatches are errors.
Extra keys and empty values are warnings: they deserve attention but may be
intentional during development.

``hermes-langlib validate --strict`` treats warnings as errors, which is useful
for release pipelines.
