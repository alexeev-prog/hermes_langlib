Installation
============

Requirements
------------

* Python 3.10 or newer.
* No mandatory native dependencies. ``orjson`` ships wheels for all supported
  platforms.

uv (recommended)
----------------

`uv <https://docs.astral.sh/uv/>`_ manages the virtual environment and the
lock file:

.. code-block:: console

   $ uv add hermes_langlib

For a development checkout:

.. code-block:: console

   $ git clone https://github.com/alexeev-prog/hermes_langlib
   $ cd hermes_langlib
   $ uv sync --group dev --group docs

pip
---

.. code-block:: console

   $ python -m pip install hermes_langlib

Optional dependencies
---------------------

Automatic translation is optional and is not installed by default:

.. code-block:: console

   $ uv add "hermes_langlib[translators]"
   # or
   $ python -m pip install "hermes_langlib[translators]"

The extra installs ``deep-translator``. Importing hermes_langlib works without
it; only calling a translation backend requires the package.

Documentation dependencies live in the ``docs`` dependency group and are only
needed to build this site:

.. code-block:: console

   $ uv sync --group docs
   $ uv run sphinx-build -W -b html docs docs/_build/html

Supported Python versions
-------------------------

The package targets Python 3.10–3.13 and is tested on every version in CI.
