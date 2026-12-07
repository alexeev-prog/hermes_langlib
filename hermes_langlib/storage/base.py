"""Core configuration value objects."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from hermes_langlib.exceptions import ConfigError
from hermes_langlib.translators.providers import Translator, TranslatorProviders


class FileTypes(str, Enum):
    """Supported configuration and locale file formats."""

    INI = "ini"
    JSON = "json"
    TOML = "toml"
    XML = "xml"
    YAML = "yaml"


@dataclass(frozen=True, slots=True)
class Config:
    """Immutable application configuration.

    The dataclass keeps the positional order of hermes_langlib 0.3, but every
    field is optional and relative paths are resolved by :func:`load_config`.

    Args:
        config_file: Path of the file the configuration was loaded from.
        locale_directory: Directory containing locale files.
        default_locale_file: File name of the default locale bundle.
        default_language: Default language tag.
        translator: Translation provider enum member or any callable
            implementing :class:`~hermes_langlib.translators.Translator`.
        fallback_language: Optional language used when the requested one is
            missing.

    Raises:
        ConfigError: If a required string field is empty.
    """

    config_file: Path | str | None = None
    locale_directory: Path | str = "locales"
    default_locale_file: str = "default.json"
    default_language: str = "en"
    translator: TranslatorProviders | Translator | None = None
    fallback_language: str | None = None

    def __post_init__(self) -> None:
        """Normalize paths and validate required fields."""
        if self.config_file is not None:
            object.__setattr__(self, "config_file", Path(self.config_file))
        object.__setattr__(self, "locale_directory", Path(self.locale_directory))

        if not self.default_locale_file:
            raise ConfigError("default_locale_file must not be empty")
        if not self.default_language.strip():
            raise ConfigError("default_language must not be empty")
        if self.fallback_language is not None and not self.fallback_language.strip():
            raise ConfigError("fallback_language must not be empty when provided")

    @property
    def locale_path(self) -> Path:
        """Return the locale directory as a :class:`pathlib.Path`."""
        return Path(self.locale_directory)

    @property
    def config_path(self) -> Path | None:
        """Return the configuration path as :class:`pathlib.Path` or ``None``."""
        if self.config_file is None:
            return None
        return Path(self.config_file)
