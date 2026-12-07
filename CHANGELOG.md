# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.4.0] - 2026-12-07

### Added

- Full type annotations, `py.typed`, and a `mypy --strict` configuration.
- CLDR-inspired plural rules for 29 languages (`zero`, `one`, `two`, `few`,
  `many`, `other`) with an explicit `zero` override.
- Locale-aware formatting helpers: `format_number`, `format_percent`,
  `format_date`, `format_datetime`.
- Language negotiation: `normalize_language_tag`, `parse_accept_language`,
  `match_language`, `negotiate_language`.
- Catalog validation (`validate_catalog`, `Issue`) and a CLI with `validate`,
  `stats`, `missing`, `locales` and `export` commands.
- Optional lazy translation backends behind the `translators` extra.
- `NullCache`, cache statistics, `prune()`, `get_or_set()`, and an injectable
  cache clock.
- Flat one-language locale bundles and dotted-path key lookup.
- `LocaleManager.catalog()`, `missing_keys`, `use_language()`, `add_locale_file`,
  `add_translations()`, `reload()`, and strict mode.
- Atomic export of catalogs to JSON, TOML and YAML.
- Sphinx documentation, GitHub Actions for lint/types/tests/docs/build, a
  release workflow using PyPI trusted publishing, and Dependabot config.
- `uv.lock`, a `Makefile`, new runnable examples, and a migration guide.

### Changed

- Packaging migrated from Poetry to PEP 621 + hatchling + uv. Python 3.10+.
- Runtime dependencies reduced to `orjson`, `PyYAML`, `tomli` (3.10 only) and
  `tomli-w`; `deep-translator` is optional.
- `load_config` resolves relative locale directories against the configuration
  file directory.
- Unknown translator names now raise an error instead of returning `None`.
- `check_for_update` returns `VersionInfo | None` and is no longer called on
  import; version comparison is numeric.
- `Config` is a frozen dataclass with validation and optional `config_file`.
- `InMemoryCache` is thread-safe, uses LRU eviction, supports TTL, and caches
  `None` values correctly.
- `SingletonCache` initialises its underlying cache only once.
- Message interpolation is strict and raises `MissingParameterError` instead of
  leaking `KeyError`.
- YAML configuration is parsed with `safe_load`.
- INI and XML files are parsed into mappings; INI dotted keys are expanded.

### Fixed

- Importing the library performed a blocking network request and installed a
  Rich traceback handler.
- Version comparison summed version components, producing wrong results for
  equal sums.
- `Locale.get_items` mutated the requested language, skipped files and could
  return `None` from a method typed as returning a mapping.
- `PluralFormatter` converted a missing count to the string `"None"` and never
  raised the intended error.
- `LocaleManager` crashed on unknown languages and on mappings without a
  `plural` key, and its `_prepare_key` regex broke on punctuation and keys
  containing regex metacharacters.
- The singleton cache re-initialised its underlying cache on every
  construction.
- The `cached` decorator did not cache `None` results and used an invalid
  default key function signature.
- `LocaleStorage.get_supported_locales` crashed on list indexes and on files
  without a `locales` section.
- Tests depended on the current working directory and performed real network
  translation.
- `storage.__all__` was misspelled as `all`, and `isort` was a runtime
  dependency.
- Nix packaging referenced the deleted Poetry lock file.

### Removed

- Poetry metadata and `poetry.lock`.
- `rich`, `requests`, `isort` and the `configparser` backport from runtime
  dependencies.
- The empty `hermes_langlib.datasets` package and duplicated `format-code.py`
  scripts.
- Import-time update checks and console output.

### Breaking

- Python 3.10 is now the minimum supported version.
- `check_for_update()` returns a dataclass instead of printing and returning
  `True`.
- `TranslatorProviders` still works, but importing it no longer imports
  `deep-translator`; install the extra to translate.
- Missing languages now follow the documented fallback chain instead of
  returning the key or raising an unrelated `AttributeError`.
- `Config` is frozen.

See `docs/migration.rst` for a detailed migration guide.
