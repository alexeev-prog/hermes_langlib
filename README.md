# hermes_langlib

**Fast, lightweight and high-load oriented i18n / l10n toolkit for Python.**

[![CI](https://github.com/alexeev-prog/hermes_langlib/actions/workflows/ci.yml/badge.svg)](https://github.com/alexeev-prog/hermes_langlib/actions/workflows/ci.yml)
[![Docs](https://github.com/alexeev-prog/hermes_langlib/actions/workflows/docs.yml/badge.svg)](https://alexeev-prog.github.io/hermes_langlib/)
[![PyPI](https://img.shields.io/pypi/v/hermes_langlib?style=flat-square)](https://pypi.org/project/hermes_langlib/)
[![Python](https://img.shields.io/pypi/pyversions/hermes_langlib?style=flat-square)](https://pypi.org/project/hermes_langlib/)
[![License](https://img.shields.io/github/license/alexeev-prog/hermes_langlib?style=flat-square)](LICENSE)
[![Coverage](https://img.shields.io/badge/coverage-100%25-brightgreen?style=flat-square)](#quality)
[![mypy](https://img.shields.io/badge/mypy-strict-blue?style=flat-square)](#quality)

Hermes LangLib loads translations from JSON, TOML, YAML, INI or XML, renders
them with CLDR-aware plural rules and strict interpolation, and adds
locale-aware formatting, language negotiation and an optional translation
backend. It has no import-time side effects, no network calls on import, and a
small dependency footprint.

## Features

- **Any storage you like** — JSON, TOML, YAML, INI and XML; structured bundles
  with a language index or flat one-language files.
- **CLDR-inspired plurals** for 29 languages (`zero`, `one`, `two`, `few`,
  `many`, `other`), with legacy regex forms from 0.3 still supported.
- **Strict messages** — named placeholders, dotted paths into nested mappings,
  sentence templates, and actionable errors instead of silent `KeyError`.
- **Language negotiation** — BCP-47 normalization, `Accept-Language` parsing,
  region → language → fallback → default chains.
- **Localization helpers** — numbers, percents, dates and times without Babel.
- **Optional translation** — lazy `deep-translator` providers or any custom
  callable; the package works without the extra installed.
- **Caching** — thread-safe LRU + TTL cache with correct `None` handling,
  statistics, and automatic invalidation on catalog changes.
- **Validation + CLI** — `validate`, `stats`, `missing`, `locales`, `export`
  with CI-friendly exit codes.
- **Typed and tested** — `py.typed`, mypy `--strict`, 100% branch coverage,
  Ruff, Sphinx docs and GitHub Actions.

## Installation

```bash
uv add hermes_langlib
# or
python -m pip install hermes_langlib
```

Automatic translation is opt-in:

```bash
uv add "hermes_langlib[translators]"
```

Requires **Python 3.10+**.

## Quick start

```text
project/
├── hermes.toml
└── locales/
    └── default.json
```

`hermes.toml`:

```toml
locale_directory = "locales"
default_locale_file = "default.json"
default_language = "ru-RU"
fallback_language = "en"
```

`locales/default.json`:

```json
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
```

```python
from hermes_langlib import LocaleManager, load_config

config = load_config("hermes.toml")
i18n = LocaleManager(config)

i18n.get("title")                  # Библиотека для интернационализации
i18n.get("greeting", name="Мир")   # Привет, Мир!
i18n.get("mails", count=0)         # У вас нет писем
i18n.get("mails", count=2)         # У вас 2 письма
i18n.get("mails", count=5)         # У вас 5 писем

i18n.set_language("en")
i18n.get("greeting", name="Ada")   # Hello, Ada!
```

Relative `locale_directory` paths are resolved against the configuration file
directory, so the example works from any working directory.

## Localization helpers

```python
from datetime import date, datetime
from hermes_langlib import format_date, format_datetime, format_number, format_percent

format_number(1234.5, "de")                 # 1.234,5
format_number(1234.5, "en", decimals=2)     # 1,234.50
format_percent(0.125, "ru", decimals=1)     # 12,5 %
format_date(date(2026, 12, 7), "ru", style="long")       # 7 декабря 2026
format_datetime(datetime(2026, 12, 7, 14, 5), "en")      # 12/07/2026, 02:05 PM
```

For full CLDR coverage (currencies, timezones, etc.) combine the library with
Babel.

## Language negotiation

```python
from hermes_langlib import negotiate_language

available = ["ru-RU", "en-US"]
negotiate_language(available, "en-GB,en;q=0.9")   # 'en-US'
negotiate_language(available, ["de", "ru"])        # 'ru-RU'
```

## Translation (optional)

```python
i18n.translate("You have three new mails", "en", "ru")
```

Set `translator = "google"` in the config, or pass any
`(source, target, phrase) -> str` callable. Without a configured backend
`translate()` raises `TranslatorUnavailableError`; nothing is fetched
implicitly.

## Command line

```bash
hermes-langlib validate hermes.toml --strict
hermes-langlib stats hermes.toml
hermes-langlib missing hermes.toml
hermes-langlib locales hermes.toml
hermes-langlib export hermes.toml --output build/catalog.yaml
```

`validate` exits with `1` on errors (or warnings in `--strict` mode) and `2`
on configuration/usage errors, which makes it suitable for CI.

## Configuration in `pyproject.toml`

```toml
[tool.hermes-langlib]
locale_directory = "locales"
default_locale_file = "default.json"
default_language = "en-US"
```

```bash
hermes-langlib validate pyproject.toml --section tool.hermes-langlib
```

## Quality

| Check | Command |
| --- | --- |
| Lint / format | `uv run ruff check .` · `uv run ruff format --check .` |
| Types | `uv run mypy hermes_langlib tests` |
| Tests + coverage | `uv run pytest` (100% branch coverage enforced) |
| Docs | `uv run sphinx-build -W -b html docs docs/_build/html` |
| Build | `uv build` |

All checks run in GitHub Actions on Python 3.10–3.13.

## Documentation

- Full guide: <https://alexeev-prog.github.io/hermes_langlib/>
- Migration from 0.3: <https://github.com/alexeev-prog/hermes_langlib/blob/main/docs/migration.rst>
- Changelog: <https://github.com/alexeev-prog/hermes_langlib/blob/main/CHANGELOG.md>
- Examples: <https://github.com/alexeev-prog/hermes_langlib/tree/main/examples>

## Development

```bash
git clone https://github.com/alexeev-prog/hermes_langlib
cd hermes_langlib
uv sync --group dev --group docs
make check
```

See [`docs/contributing.rst`](https://github.com/alexeev-prog/hermes_langlib/blob/main/docs/contributing.rst) for conventions.

## License

GNU LGPL 2.1 or later. See [`LICENSE`](https://github.com/alexeev-prog/hermes_langlib/blob/main/LICENSE).
