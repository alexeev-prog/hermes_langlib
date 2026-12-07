"""Utility and exception tests."""

from __future__ import annotations

from hermes_langlib.exceptions import (
    ConfigError,
    ConfigFileNotFoundError,
    FormattingError,
    LanguageNotFoundError,
    MissingParameterError,
    MissingTranslationError,
)
from hermes_langlib.utils.patterns import Singleton


class First(metaclass=Singleton):
    def __init__(self, value: int = 1) -> None:
        self.value = value


class Second(metaclass=Singleton):
    pass


def test_singleton_returns_same_instance() -> None:
    first = First(5)
    second = First(10)
    assert first is second
    assert first.value == 5


def test_singleton_per_class() -> None:
    assert id(First()) != id(Second())


def test_language_error_messages() -> None:
    with_available = LanguageNotFoundError("de-DE", ["ru-RU", "en-US"])
    assert with_available.language == "de-DE"
    assert with_available.available == ("ru-RU", "en-US")
    assert "available: ru-RU, en-US" in str(with_available)

    without_available = LanguageNotFoundError("de-DE")
    assert str(without_available) == "Language 'de-DE' is not available"


def test_missing_translation_error() -> None:
    error = MissingTranslationError("title", "ru-RU")
    assert error.key == "title"
    assert error.language == "ru-RU"
    assert "title" in str(error)
    assert isinstance(error, KeyError)


def test_missing_parameter_error() -> None:
    error = MissingParameterError("name")
    assert error.parameter == "name"
    assert "name" in str(error)
    assert isinstance(error, FormattingError)
    assert isinstance(error, KeyError)


def test_config_file_not_found_is_multiple_inheritance() -> None:
    error = ConfigFileNotFoundError("missing")
    assert isinstance(error, ConfigError)
    assert isinstance(error, FileNotFoundError)


def test_error_without_args_uses_attribute() -> None:
    language_error = LanguageNotFoundError("de")
    language_error.args = ()
    assert str(language_error) == "de"

    translation_error = MissingTranslationError("key", "ru")
    translation_error.args = ()
    assert str(translation_error) == "key"

    parameter_error = MissingParameterError("value")
    parameter_error.args = ()
    assert str(parameter_error) == "value"
