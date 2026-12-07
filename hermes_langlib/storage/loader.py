"""Loading of application configuration files."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import Any, cast

from hermes_langlib.exceptions import (
    ConfigError,
    ConfigFileNotFoundError,
    TranslationError,
)
from hermes_langlib.storage.base import Config
from hermes_langlib.storage.config_provider import ConfigurationProvider
from hermes_langlib.translators.providers import Translator, TranslatorProviders

_REQUIRED_KEYS: tuple[str, ...] = (
    "locale_directory",
    "default_locale_file",
    "default_language",
)


def get_translation_provider(provider_name: str | None) -> TranslatorProviders | None:
    """Resolve a translator name to an enum member.

    Args:
        provider_name: Provider name such as ``"google"``; ``None`` or an empty
            string means "no translator".

    Returns:
        The matching enum member or ``None``.

    Raises:
        UnsupportedTranslatorError: If the name is unknown.
    """
    if provider_name is None or not str(provider_name).strip():
        return None
    return TranslatorProviders.from_name(str(provider_name))


def _resolve_translator(value: Any) -> TranslatorProviders | Translator | None:
    """Convert the raw ``translator`` config value to a callable provider."""
    if value is None or value == "":
        return None
    if isinstance(value, TranslatorProviders):
        return value
    if isinstance(value, str):
        try:
            return get_translation_provider(value)
        except TranslationError as exc:
            raise ConfigError(f"Invalid translator in config: {exc}") from exc
    if callable(value):
        return cast("Translator", value)
    raise ConfigError(
        f"translator must be a provider name or a callable, got {type(value).__name__}",
    )


def load_config(
    filename: str | Path,
    *,
    section: str | Sequence[str] | None = None,
) -> Config:
    """Load an application configuration.

    Relative ``locale_directory`` values are resolved against the directory of
    the configuration file, which makes the library independent of the current
    working directory.

    Args:
        filename: Path to a JSON, TOML, YAML, INI or XML file.
        section: Optional dotted section path, for example
            ``"tool.hermes-langlib"`` when reading ``pyproject.toml``.

    Returns:
        A validated immutable configuration.

    Raises:
        ConfigFileNotFoundError: If the file does not exist.
        ConfigError: If a required key is missing, a value has the wrong type,
            or the translator name is unknown.
        UnsupportedFormatError: If the extension is not supported.

    Examples:
        >>> config = load_config("hermes.toml")  # doctest: +SKIP
        >>> config.default_language  # doctest: +SKIP
        'ru-RU'
    """
    path = Path(filename)
    if not path.exists():
        raise ConfigFileNotFoundError(f"Config file {str(path)!r} does not exist")

    config_path = path.resolve()
    data = ConfigurationProvider(config_path, section=section)()

    missing = [key for key in _REQUIRED_KEYS if not data.get(key)]
    if missing:
        raise ConfigError(
            f"Config {str(config_path)!r} is missing required keys: {', '.join(missing)}",
        )

    locale_directory = Path(str(data["locale_directory"]))
    if not locale_directory.is_absolute():
        locale_directory = (config_path.parent / locale_directory).resolve()

    fallback_language = data.get("fallback_language")
    if fallback_language is not None and not isinstance(fallback_language, str):
        raise ConfigError("fallback_language must be a string")

    return Config(
        config_file=config_path,
        locale_directory=locale_directory,
        default_locale_file=str(data["default_locale_file"]),
        default_language=str(data["default_language"]),
        translator=_resolve_translator(data.get("translator")),
        fallback_language=fallback_language,
    )
