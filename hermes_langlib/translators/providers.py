"""Translation backends.

Translation is an optional feature: ``deep-translator`` is imported lazily on
the first translated phrase, so importing hermes_langlib never requires the
extra package or network access.
"""

from __future__ import annotations

from enum import Enum
from importlib import import_module
from typing import Any, Protocol, cast, runtime_checkable

from hermes_langlib.exceptions import (
    TranslationError,
    TranslatorUnavailableError,
    UnsupportedTranslatorError,
)


@runtime_checkable
class Translator(Protocol):
    """Protocol implemented by a translation backend."""

    def __call__(self, source: str, target: str, phrase: str, /) -> str:
        """Translate ``phrase`` from ``source`` to ``target``.

        Args:
            source: Source language tag or ``"auto"``.
            target: Target language tag.
            phrase: Text to translate.

        Returns:
            The translated text.
        """
        ...


class TranslatorProvider:
    """Lazy adapter around a ``deep-translator`` translator class.

    Args:
        translator: Either a translator class or an import path in the form
            ``"module:Attribute"``.  Import paths are resolved on first use.
        name: Human-readable provider name used in error messages.
    """

    def __init__(self, translator: type[Any] | str, name: str = "") -> None:
        self.translator = translator
        self.name = name

    def _resolve(self) -> type[Any]:
        """Resolve the translator class, importing the optional dependency."""
        if not isinstance(self.translator, str):
            return self.translator

        module_name, _, attribute = self.translator.partition(":")
        if not module_name or not attribute:
            raise TranslatorUnavailableError(
                f"Invalid translator import path: {self.translator!r}",
            )
        try:
            module = import_module(module_name)
        except ImportError as exc:
            raise TranslatorUnavailableError(
                "Translation requires the optional dependency: "
                "install it with `pip install hermes_langlib[translators]`",
            ) from exc
        try:
            return cast("type[Any]", getattr(module, attribute))
        except AttributeError as exc:
            raise TranslatorUnavailableError(
                f"Translator {attribute!r} is missing from {module_name!r}",
            ) from exc

    def __call__(self, source: str, target: str, phrase: str, /) -> str:
        """Translate a phrase with the underlying provider.

        Args:
            source: Source language tag or ``"auto"``.
            target: Target language tag.
            phrase: Text to translate.

        Returns:
            The translated text.

        Raises:
            TranslationError: If the provider raises or returns a non-string.
            TranslatorUnavailableError: If the optional dependency is missing.
        """
        factory = self._resolve()
        try:
            backend = factory(source=source, target=target)
            result = backend.translate(phrase)
        except TranslatorUnavailableError:
            raise
        except Exception as exc:
            label = self.name or getattr(factory, "__name__", "translator")
            raise TranslationError(f"Translator {label!r} failed: {exc}") from exc

        if not isinstance(result, str):
            raise TranslationError(
                f"Translator {self.name or 'translator'!r} returned "
                f"{type(result).__name__}, expected str",
            )
        return result


class TranslatorProviders(Enum):
    """Supported ``deep-translator`` backends.

    Members are lazy: nothing is imported until a provider is called.
    """

    google = TranslatorProvider("deep_translator:GoogleTranslator", "google")
    chatgpt = TranslatorProvider("deep_translator:ChatGptTranslator", "chatgpt")
    microsoft = TranslatorProvider("deep_translator:MicrosoftTranslator", "microsoft")
    pons = TranslatorProvider("deep_translator:PonsTranslator", "pons")
    linguee = TranslatorProvider("deep_translator:LingueeTranslator", "linguee")
    mymemory = TranslatorProvider("deep_translator:MyMemoryTranslator", "mymemory")
    yandex = TranslatorProvider("deep_translator:YandexTranslator", "yandex")
    papago = TranslatorProvider("deep_translator:PapagoTranslator", "papago")
    deepl = TranslatorProvider("deep_translator:DeeplTranslator", "deepl")
    qcri = TranslatorProvider("deep_translator:QcriTranslator", "qcri")

    @classmethod
    def from_name(cls, name: str) -> TranslatorProviders:
        """Resolve a provider by its case-insensitive name.

        Args:
            name: Provider name such as ``"google"``.

        Returns:
            The matching enum member.

        Raises:
            UnsupportedTranslatorError: If the name is unknown.
        """
        try:
            return cls[name.strip().lower()]
        except KeyError as exc:
            supported = ", ".join(member.name for member in cls)
            raise UnsupportedTranslatorError(
                f"Unknown translator {name!r}; supported: {supported}",
            ) from exc


SUPPORTED_TRANSLATORS: tuple[str, ...] = tuple(member.name for member in TranslatorProviders)
"""Names of all built-in translation providers."""
