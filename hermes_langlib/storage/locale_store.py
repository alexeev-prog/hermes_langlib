"""Storage for locale bundles.

A locale bundle may be either structured (a ``locales`` index plus per-language
tables) or flat (a single language per file).  The storage keeps the raw data
and offers lookup helpers used by :class:`~hermes_langlib.locales.manager.LocaleManager`.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterator
from pathlib import Path
from typing import Any, cast

from hermes_langlib.exceptions import (
    ConfigError,
    InvalidLocaleDataError,
    LanguageNotFoundError,
)
from hermes_langlib.negotiation import normalize_language_tag
from hermes_langlib.storage.config_provider import ConfigurationProvider


def _normalize_or_none(tag: object) -> str | None:
    """Normalize a language tag, returning ``None`` for invalid values."""
    try:
        return normalize_language_tag(str(tag))
    except ValueError:
        return None


class BaseStorage(ABC):
    """Abstract locale storage."""

    @abstractmethod
    def load(self) -> dict[str, Any]:
        """Load the locale data.

        Returns:
            The raw mapping from the underlying file.
        """

    @abstractmethod
    def get_supported_locales(
        self,
        dictionary_for_default: bool = False,
    ) -> list[str] | list[dict[str, list[str]]]:
        """Return the languages declared by the bundle.

        Args:
            dictionary_for_default: Return grouped ``{language: [variants]}``
                mappings instead of a flat list.

        Returns:
            Declared languages.
        """


class LocaleStorage(BaseStorage):
    """File-backed locale storage.

    Args:
        filename: Path to a JSON, TOML, YAML, INI or XML locale file.

    Raises:
        InvalidLocaleDataError: If the file is malformed or its top-level value
            is not a mapping.
    """

    def __init__(self, filename: str | Path) -> None:
        self.filename = str(filename)
        self.provider = ConfigurationProvider(self.filename)
        self.locales: dict[str, Any] = self._load_locales()

    def _load_locales(self) -> dict[str, Any]:
        """Load and validate the raw locale mapping."""
        try:
            data = self.provider()
        except ConfigError as exc:
            raise InvalidLocaleDataError(
                f"Invalid locale file {self.filename!r}: {exc}",
            ) from exc
        return data

    def load(self) -> dict[str, Any]:
        """Load the locale data from disk.

        Returns:
            The raw mapping.
        """
        return self._load_locales()

    def reload(self) -> None:
        """Reload the file from disk."""
        self.locales = self._load_locales()

    @property
    def path(self) -> Path:
        """Return the storage path."""
        return Path(self.filename)

    @property
    def is_flat(self) -> bool:
        """Return whether the bundle contains a single flat language table."""
        return "locales" not in self.locales

    def _index_entries(self) -> list[tuple[str, list[str]]]:
        """Return normalized ``(language, variants)`` pairs from the index.

        Raises:
            InvalidLocaleDataError: If the ``locales`` index is malformed.
        """
        index = self.locales.get("locales")
        if isinstance(index, list):
            return [(str(item), []) for item in index]
        if not isinstance(index, dict):
            raise InvalidLocaleDataError(
                f"Locale file {self.filename!r}: 'locales' must be a mapping or a list",
            )

        entries: list[tuple[str, list[str]]] = []
        for group, variants in index.items():
            if isinstance(variants, str):
                normalized_variants = [variants]
            elif isinstance(variants, (list, tuple)):
                normalized_variants = [str(item) for item in variants]
            else:
                raise InvalidLocaleDataError(
                    f"Locale file {self.filename!r}: variants of {str(group)!r} "
                    "must be a string or a list",
                )
            entries.append((str(group), normalized_variants))
        return entries

    def get_supported_locales(
        self,
        dictionary_for_default: bool = False,
    ) -> list[str] | list[dict[str, list[str]]]:
        """Return the languages declared in the ``locales`` index.

        Args:
            dictionary_for_default: Return ``[{group: [variants]}]`` instead of
                a flat list.

        Returns:
            Declared language tags.  An empty list is returned for flat files
            without an index.
        """
        if self.is_flat:
            return []

        entries = self._index_entries()
        if dictionary_for_default:
            return [{group: variants} for group, variants in entries]

        languages: list[str] = []
        for group, variants in entries:
            languages.append(group)
            languages.extend(variants)
        return languages

    def supported_languages(self) -> list[str]:
        """Return normalized language tags available for lookup.

        Returns:
            Deduplicated normalized tags in declaration order.
        """
        if self.is_flat:
            return []
        languages: list[str] = []
        for group, variants in self._index_entries():
            candidates = variants or [group]
            for candidate in candidates:
                normalized = _normalize_or_none(candidate)
                if normalized is not None and normalized not in languages:
                    languages.append(normalized)
        return languages

    def get_table(self, language: str) -> dict[str, Any] | None:
        """Return the translation table for ``language``.

        Args:
            language: Language tag.

        Returns:
            The translation mapping, or ``None`` when the language is absent.
            For flat files the whole file is returned.
        """
        if self.is_flat:
            return dict(self.locales)

        target = _normalize_or_none(language)
        if target is None:
            return None

        for group, variants in self._index_entries():
            group_table = self.locales.get(group)
            if not isinstance(group_table, dict):
                continue

            for table_key, table in group_table.items():
                if _normalize_or_none(table_key) == target and isinstance(table, dict):
                    return cast("dict[str, Any]", table)

            if _normalize_or_none(group) != target:
                group_normalized = _normalize_or_none(group)
                if group_normalized is None or group_normalized != target.split("-")[0]:
                    continue
            variant_names = {
                normalized
                for normalized in (_normalize_or_none(item) for item in variants)
                if normalized is not None
            }
            table_keys = {_normalize_or_none(key) for key in group_table}
            if not variant_names.intersection(table_keys):
                return cast("dict[str, Any]", group_table)
        return None

    def __getitem__(self, language: str) -> dict[str, Any]:
        """Return the table for ``language`` or raise.

        Args:
            language: Language tag.

        Returns:
            The translation mapping.

        Raises:
            LanguageNotFoundError: If the language is absent.
        """
        table = self.get_table(language)
        if table is None:
            raise LanguageNotFoundError(language, self.supported_languages())
        return table

    def __iter__(self) -> Iterator[str]:
        """Iterate over normalized language tags."""
        return iter(self.supported_languages())

    def __len__(self) -> int:
        """Return the number of available languages."""
        return len(self.supported_languages())
