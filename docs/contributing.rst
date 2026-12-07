Contributing
============

Development setup
-----------------

.. code-block:: console

   $ git clone https://github.com/alexeev-prog/hermes_langlib
   $ cd hermes_langlib
   $ uv sync --group dev --group docs

Run the checks:

.. code-block:: console

   $ uv run ruff check .
   $ uv run ruff format --check .
   $ uv run mypy hermes_langlib tests
   $ uv run pytest

Or use the Makefile:

.. code-block:: console

   $ make check      # lint + types + tests
   $ make format     # apply fixes
   $ make docs       # build documentation
   $ make build      # build sdist and wheel

Tests
-----

* Every new branch needs a test; CI enforces 100% branch coverage.
* Tests must not access the network, the real clock or the current working
  directory. Use ``tmp_path``, ``monkeypatch`` and fake clocks.
* Public functions need Google-style docstrings.

Types
-----

* ``mypy --strict`` covers both the package and the tests.
* Public APIs must not accept or return unannotated ``Any``.
* Optional dependencies are imported lazily and isolated behind a protocol.

Code style
----------

* Ruff is the single formatter and linter; line length is 100.
* Prefer small functions and dataclasses over deep inheritance.
* Do not add comments that restate the code; document **why** in docstrings.
* Keep the runtime dependency set minimal.

Documentation
-------------

* Docs live in ``docs/`` and are built with Sphinx and Furo.
* Reference public APIs through ``automodule``; examples must be runnable.
* The docs build runs with ``-W`` in CI, so warnings are errors.

Commits and pull requests
-------------------------

* Keep commits focused; explain the motivation in the message.
* Update ``CHANGELOG.md`` under ``[Unreleased]`` for user-visible changes.
* Add migration notes for breaking changes.
* CI must be green before review.
