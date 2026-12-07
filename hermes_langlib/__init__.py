"""Hermes LangLib — a fast, lightweight i18n and l10n toolkit.

The package exposes a small, typed API:

* :class:`~hermes_langlib.locales.LocaleManager` for message lookup;
* :func:`~hermes_langlib.storage.load_config` for configuration;
* pluralization, locale-aware formatting and language negotiation helpers;
* optional lazy translation backends;
* a validation module and a CLI.

Importing the package performs no network requests and does not require the
optional ``deep-translator`` dependency.
"""

from __future__ import annotations

from hermes_langlib._version import __version__
from hermes_langlib.caching import (
    MISSING,
    CacheBase,
    CacheFactory,
    InMemoryCache,
    NullCache,
    SingletonCache,
    cached,
)
from hermes_langlib.exceptions import (
    ConfigError,
    ConfigFileNotFoundError,
    DuplicateLocaleError,
    FormattingError,
    HermesLangLibError,
    InvalidLocaleDataError,
    LanguageNotFoundError,
    LocaleError,
    MissingParameterError,
    MissingTranslationError,
    TranslationError,
    TranslatorUnavailableError,
    UnsupportedFormatError,
    UnsupportedTranslatorError,
)
from hermes_langlib.formatter import BaseFormatter, PluralFormatter, format_message
from hermes_langlib.l10n import (
    DateStyle,
    NumberSymbols,
    format_date,
    format_datetime,
    format_number,
    format_percent,
)
from hermes_langlib.locales import Locale, LocaleManager
from hermes_langlib.negotiation import (
    match_language,
    negotiate_language,
    normalize_language_tag,
    parse_accept_language,
)
from hermes_langlib.plurals import (
    PLURAL_CATEGORIES,
    SUPPORTED_PLURAL_LANGUAGES,
    PluralCategory,
    plural_category,
    select_plural_form,
)
from hermes_langlib.storage import (
    BaseStorage,
    Config,
    ConfigurationProvider,
    FileTypes,
    LocaleStorage,
    dump_data,
    get_file_extension,
    get_translation_provider,
    load_config,
    load_data,
)
from hermes_langlib.translators import (
    SUPPORTED_TRANSLATORS,
    Translator,
    TranslatorProvider,
    TranslatorProviders,
)
from hermes_langlib.updates import VersionInfo, check_for_update
from hermes_langlib.validation import Issue, flatten_table, validate_catalog

__all__ = [
    "MISSING",
    "PLURAL_CATEGORIES",
    "SUPPORTED_PLURAL_LANGUAGES",
    "SUPPORTED_TRANSLATORS",
    "BaseFormatter",
    "BaseStorage",
    "CacheBase",
    "CacheFactory",
    "Config",
    "ConfigError",
    "ConfigFileNotFoundError",
    "ConfigurationProvider",
    "DateStyle",
    "DuplicateLocaleError",
    "FileTypes",
    "FormattingError",
    "HermesLangLibError",
    "InMemoryCache",
    "InvalidLocaleDataError",
    "Issue",
    "LanguageNotFoundError",
    "Locale",
    "LocaleError",
    "LocaleManager",
    "LocaleStorage",
    "MissingParameterError",
    "MissingTranslationError",
    "NullCache",
    "NumberSymbols",
    "PluralCategory",
    "PluralFormatter",
    "SingletonCache",
    "TranslationError",
    "Translator",
    "TranslatorProvider",
    "TranslatorProviders",
    "TranslatorUnavailableError",
    "UnsupportedFormatError",
    "UnsupportedTranslatorError",
    "VersionInfo",
    "__version__",
    "cached",
    "check_for_update",
    "dump_data",
    "flatten_table",
    "format_date",
    "format_datetime",
    "format_message",
    "format_number",
    "format_percent",
    "get_file_extension",
    "get_translation_provider",
    "load_config",
    "load_data",
    "match_language",
    "negotiate_language",
    "normalize_language_tag",
    "parse_accept_language",
    "plural_category",
    "select_plural_form",
    "validate_catalog",
]
