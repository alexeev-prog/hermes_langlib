"""A single locale bundle."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from hermes_langlib.negotiation import normalize_language_tag
from hermes_langlib.storage.locale_store import LocaleStorage


class Locale:
    """A locale bundle loaded from one file.

    The class supports both structured bundles (with a ``locales`` index) and
    flat bundles (one language per file).  For flat bundles the language is
    inferred from ``language``, then from the file stem.

    Args:
        locale_directory: Directory containing the file.
        locale_file: File name.
        short_name: Optional identifier used by ``LocaleManager``.  Defaults to
            the file stem.
        language: Optional language tag for flat bundles.
    """

    def __init__(
        self,
        locale_directory: str | Path,
        locale_file: str,
        short_name: str | None = None,
        *,
        language: str | None = None,
    ) -> None:
        self.locale_directory = Path(locale_directory)
        self.locale_file = locale_file
        self.short_name = short_name or Path(locale_file).stem
        self.language = language
        self.storage = LocaleStorage(self.locale_directory / locale_file)

    @property
    def path(self) -> Path:
        """Return the full path of the bundle."""
        return self.locale_directory / self.locale_file

    @property
    def is_flat(self) -> bool:
        """Return whether the bundle contains a single language table."""
        return self.storage.is_flat

    @property
    def languages(self) -> list[str]:
        """Return normalized language tags provided by the bundle."""
        if not self.is_flat:
            return self.storage.supported_languages()

        hint = self.language or self.short_name
        try:
            return [normalize_language_tag(hint)]
        except ValueError:
            return []

    def _structured_items(self, language: str) -> dict[str, Any] | None:
        """Look up a table in a structured bundle."""
        table = self.storage.get_table(language)
        if table is not None:
            return table

        try:
            primary = normalize_language_tag(language).split("-")[0]
        except ValueError:
            return None

        for available in self.storage.supported_languages():
            if available.split("-")[0] == primary:
                return self.storage.get_table(available)
        return None

    def _flat_items(self, language: str) -> dict[str, Any] | None:
        """Match a flat bundle by tag or primary subtag."""
        try:
            requested = normalize_language_tag(language)
        except ValueError:
            return None

        languages = self.languages
        if not languages:
            return None

        declared = languages[0]
        if requested == declared or requested.split("-")[0] == declared.split("-")[0]:
            return dict(self.storage.locales)
        return None

    def get_items(self, language: str) -> dict[str, Any] | None:
        """Return the translation table for ``language``.

        Args:
            language: Language tag.

        Returns:
            The translation mapping or ``None`` when the bundle does not
            provide the language.  Flat bundles match by primary subtag, so
            ``ru`` matches a bundle declared as ``ru-RU``.
        """
        if self.is_flat:
            return self._flat_items(language)
        return self._structured_items(language)

    def get_supported_locales(
        self,
        dictionary_for_default: bool = False,
    ) -> list[str] | list[dict[str, list[str]]]:
        """Return languages declared by the bundle.

        Args:
            dictionary_for_default: Return grouped mappings instead of a flat
                list.

        Returns:
            Declared languages.
        """
        return self.storage.get_supported_locales(
            dictionary_for_default=dictionary_for_default,
        )
