Command line interface
======================

The ``hermes-langlib`` executable (also available as
``python -m hermes_langlib``) validates, inspects and exports catalogs.

.. code-block:: console

   $ hermes-langlib --help
   $ hermes-langlib --version

All commands accept a configuration path. ``--section`` reads a table from
``pyproject.toml`` and ``--language`` selects the reference language for
comparisons.

validate
--------

.. code-block:: console

   $ hermes-langlib validate hermes.toml
   $ hermes-langlib validate pyproject.toml --section tool.hermes-langlib
   $ hermes-langlib validate hermes.toml --language en-US --strict

Exit codes:

* ``0`` — no errors (and no warnings with ``--strict``);
* ``1`` — validation errors (or warnings in strict mode);
* ``2`` — configuration, file or usage error.

Example output:

.. code-block:: text

   error: missing-translation [en-US] title: Key is missing in this language
   warning: extra-key [en-US] legacy: Key is not present in the reference language

   1 error(s), 1 warning(s)

stats
-----

.. code-block:: console

   $ hermes-langlib stats hermes.toml
   reference: ru-RU
   language              keys   missing    coverage
   en-US                    2         0      100.0%
   ru-RU                    2         0      100.0%

missing
-------

Prints ``language<TAB>key`` for every key absent from a non-reference language:

.. code-block:: console

   $ hermes-langlib missing hermes.toml
   en-US	title

locales
-------

Lists languages and key counts:

.. code-block:: console

   $ hermes-langlib locales hermes.toml
   en-US	2
   ru-RU	2

export
------

Writes the merged catalog as JSON, TOML or YAML:

.. code-block:: console

   $ hermes-langlib export hermes.toml --output build/catalog.json
   $ hermes-langlib export hermes.toml --format toml --output build/catalog.txt
   $ hermes-langlib export hermes.toml > catalog.yaml

The format is inferred from the output suffix when ``--format`` is omitted;
stdout defaults to JSON. Output files are written atomically.

CI usage
--------

.. code-block:: yaml

   - name: Validate translations
     run: uv run hermes-langlib validate pyproject.toml --section tool.hermes-langlib --strict

The CLI never contacts translation services and never mutates source files.
