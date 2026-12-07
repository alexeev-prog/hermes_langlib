"""Translation backend tests."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest
from hermes_langlib.exceptions import (
    TranslationError,
    TranslatorUnavailableError,
    UnsupportedTranslatorError,
)
from hermes_langlib.translators import providers
from hermes_langlib.translators.providers import (
    SUPPORTED_TRANSLATORS,
    TranslatorProvider,
    TranslatorProviders,
)


class FakeTranslator:
    """Minimal deep-translator compatible backend."""

    def __init__(self, source: str, target: str) -> None:
        self.source = source
        self.target = target

    def translate(self, phrase: str) -> str:
        return f"{self.source}->{self.target}: {phrase}"


def test_provider_with_class() -> None:
    provider = TranslatorProvider(FakeTranslator, "fake")
    assert provider("en", "ru", "hello") == "en->ru: hello"


def test_provider_with_import_path(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_import(name: str) -> Any:
        assert name == "fake_module"
        return SimpleNamespace(Backend=FakeTranslator)

    monkeypatch.setattr(providers, "import_module", fake_import)
    provider = TranslatorProvider("fake_module:Backend", "fake")
    assert provider("en", "ru", "hello") == "en->ru: hello"


def test_provider_missing_dependency(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_import(name: str) -> Any:
        raise ImportError(name)

    monkeypatch.setattr(providers, "import_module", fake_import)
    provider = TranslatorProvider("missing_module:Backend", "missing")
    with pytest.raises(TranslatorUnavailableError, match="optional dependency"):
        provider("en", "ru", "hello")


def test_provider_missing_attribute(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        providers,
        "import_module",
        lambda _name: SimpleNamespace(),
    )
    provider = TranslatorProvider("fake_module:Backend")
    with pytest.raises(TranslatorUnavailableError, match="missing"):
        provider("en", "ru", "hello")


def test_provider_invalid_import_path() -> None:
    provider = TranslatorProvider("no_colon")
    with pytest.raises(TranslatorUnavailableError, match="Invalid translator import path"):
        provider("en", "ru", "hello")


def test_provider_backend_error() -> None:
    class Failing:
        def __init__(self, source: str, target: str) -> None:
            del source, target

        def translate(self, phrase: str) -> str:
            raise RuntimeError(phrase)

    provider = TranslatorProvider(Failing, "failing")
    with pytest.raises(TranslationError, match="failed"):
        provider("en", "ru", "hello")


def test_provider_backend_returns_wrong_type() -> None:
    class Bad:
        def __init__(self, source: str, target: str) -> None:
            del source, target

        def translate(self, phrase: str) -> int:
            del phrase
            return 1

    provider = TranslatorProvider(Bad, "bad")
    with pytest.raises(TranslationError, match="expected str"):
        provider("en", "ru", "hello")


def test_provider_backend_unavailable_passthrough() -> None:
    class Unavailable:
        def __init__(self, source: str, target: str) -> None:
            del source, target
            raise TranslatorUnavailableError("unavailable")

    provider = TranslatorProvider(Unavailable)
    with pytest.raises(TranslatorUnavailableError, match="unavailable"):
        provider("en", "ru", "hello")


def test_from_name() -> None:
    assert TranslatorProviders.from_name("google") is TranslatorProviders.google
    assert TranslatorProviders.from_name("  DEEPL ") is TranslatorProviders.deepl
    with pytest.raises(UnsupportedTranslatorError, match="supported"):
        TranslatorProviders.from_name("unknown")


def test_supported_translators() -> None:
    assert tuple(member.name for member in TranslatorProviders) == SUPPORTED_TRANSLATORS
    assert "google" in SUPPORTED_TRANSLATORS
