"""Exception hierarchy used across :mod:`hermes_langlib`.

Every error raised by the library derives from :class:`HermesLangLibError`, so
callers can catch a single base class.  A few concrete errors also inherit from
built-in exceptions (``FileNotFoundError``, ``KeyError``) to keep the legacy
``except`` clauses working after the 0.4 rewrite.
"""

from __future__ import annotations

from collections.abc import Sequence


class HermesLangLibError(Exception):
    """Base class for every error raised by hermes_langlib."""


class ConfigError(HermesLangLibError):
    """Configuration is missing, malformed, or inconsistent."""


class ConfigFileNotFoundError(ConfigError, FileNotFoundError):
    """The configuration file does not exist."""


class UnsupportedFormatError(ConfigError):
    """The file extension does not map to a supported format."""


class LocaleError(HermesLangLibError):
    """Locale data cannot be loaded or is inconsistent."""


class InvalidLocaleDataError(LocaleError):
    """A locale file does not contain a mapping of translations."""


class LanguageNotFoundError(LocaleError, KeyError):
    """The requested language is not present in the catalog."""

    def __init__(self, language: str, available: Sequence[str] = ()) -> None:
        """Initialise the error with the language and the available languages.

        Args:
            language: The language tag that could not be found.
            available: Language tags that are present in the catalog.
        """
        self.language = language
        self.available = tuple(available)
        message = f"Language {language!r} is not available"
        if self.available:
            message += f"; available: {', '.join(self.available)}"
        super().__init__(message)

    def __str__(self) -> str:
        """Return a human-readable message without ``KeyError`` quoting."""
        return str(self.args[0]) if self.args else self.language


class DuplicateLocaleError(LocaleError):
    """Two different locale files declare the same short name."""


class MissingTranslationError(LocaleError, KeyError):
    """A translation key is absent from the selected language."""

    def __init__(self, key: str, language: str) -> None:
        """Initialise the error.

        Args:
            key: The missing translation key.
            language: The language tag where the key was looked up.
        """
        self.key = key
        self.language = language
        super().__init__(f"Translation {key!r} is missing for language {language!r}")

    def __str__(self) -> str:
        """Return a human-readable message without ``KeyError`` quoting."""
        return str(self.args[0]) if self.args else self.key


class TranslationError(HermesLangLibError):
    """A translation backend failed or is misconfigured."""


class TranslatorUnavailableError(TranslationError):
    """The optional translation backend is not installed or configured."""


class UnsupportedTranslatorError(TranslationError):
    """The requested translator provider is unknown."""


class FormattingError(HermesLangLibError):
    """A message template cannot be formatted."""


class MissingParameterError(FormattingError, KeyError):
    """A placeholder required by the template was not supplied."""

    def __init__(self, parameter: str) -> None:
        """Initialise the error.

        Args:
            parameter: Name of the missing formatting parameter.
        """
        self.parameter = parameter
        super().__init__(f"Missing required parameter: {parameter!r}")

    def __str__(self) -> str:
        """Return a human-readable message without ``KeyError`` quoting."""
        return str(self.args[0]) if self.args else self.parameter
