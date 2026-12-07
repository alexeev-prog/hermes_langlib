"""Locale manager: the main translation API of hermes_langlib."""

from __future__ import annotations

import copy
import re
import threading
from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from pathlib import Path
from typing import Any, cast

from hermes_langlib.caching import MISSING, CacheBase
from hermes_langlib.exceptions import (
    DuplicateLocaleError,
    FormattingError,
    LanguageNotFoundError,
    MissingTranslationError,
    TranslationError,
    TranslatorUnavailableError,
)
from hermes_langlib.formatter import PluralFormatter, format_message
from hermes_langlib.locales.locale import Locale
from hermes_langlib.negotiation import normalize_language_tag
from hermes_langlib.storage.base import Config
from hermes_langlib.translators.providers import TranslatorProviders


class LocaleManager:
    """Manage locale bundles and render translated messages.

    Args:
        config: Application configuration.
        locales: Additional locale file names located in
            ``config.locale_directory``.  The default locale file is always
            loaded first.
        cache: Optional cache used for rendered messages.
        strict: When ``True``, missing languages and keys raise domain
            exceptions instead of returning the key unchanged.

    Raises:
        DuplicateLocaleError: If two different files use the same short name.
        LanguageNotFoundError: If the default language is not present in any
            bundle.
        InvalidLocaleDataError: If a bundle cannot be parsed.
    """

    def __init__(
        self,
        config: Config,
        locales: Sequence[str] | None = None,
        *,
        cache: CacheBase | None = None,
        strict: bool = False,
    ) -> None:
        self.config = config
        self.strict = strict
        self.cache = cache
        self.locales: dict[str, Locale] = {}
        self._tables: dict[str, dict[str, Any]] = {}
        self._patterns: dict[int, re.Pattern[str]] = {}
        self._missing: set[tuple[str, str]] = set()
        self._current_language: str | None = None
        self._lock = threading.RLock()

        with self._lock:
            self._register_locale(
                Locale(
                    config.locale_path,
                    config.default_locale_file,
                    language=config.default_language,
                ),
            )
            for locale_file in locales or ():
                self._register_locale(
                    Locale(
                        config.locale_path,
                        locale_file,
                        language=Path(locale_file).stem,
                    ),
                )
            self._rebuild_tables()

    def _register_locale(self, locale: Locale) -> None:
        """Register a bundle, rejecting short-name collisions."""
        existing = self.locales.get(locale.short_name)
        if existing is not None:
            if existing.path == locale.path:
                return
            raise DuplicateLocaleError(
                f"Locale short name {locale.short_name!r} is used by both "
                f"{str(existing.path)!r} and {str(locale.path)!r}",
            )
        self.locales[locale.short_name] = locale

    def _rebuild_tables(self) -> None:
        """Merge every bundle into a language-indexed catalog."""
        tables: dict[str, dict[str, Any]] = {}
        for locale in self.locales.values():
            for language in locale.languages:
                table = locale.get_items(language)
                if table is None:
                    continue
                merged = tables.setdefault(normalize_language_tag(language), {})
                for key, value in table.items():
                    merged[str(key)] = value

        self._tables = tables
        self._patterns.clear()

        try:
            default_language = normalize_language_tag(self.config.default_language)
        except ValueError as exc:
            raise LanguageNotFoundError(self.config.default_language, sorted(tables)) from exc
        if default_language not in tables:
            raise LanguageNotFoundError(default_language, sorted(tables))

    @property
    def languages(self) -> list[str]:
        """Return normalized language tags available in the catalog."""
        with self._lock:
            return sorted(self._tables)

    @property
    def current_language(self) -> str:
        """Return the active language tag."""
        if self._current_language is not None:
            return self._current_language
        return normalize_language_tag(self.config.default_language)

    @property
    def missing_keys(self) -> frozenset[tuple[str, str]]:
        """Return ``(language, key)`` pairs that could not be found."""
        with self._lock:
            return frozenset(self._missing)

    def clear_missing(self) -> None:
        """Reset the collected missing-key statistics."""
        with self._lock:
            self._missing.clear()

    def catalog(self) -> dict[str, dict[str, Any]]:
        """Return a deep copy of the merged catalog."""
        with self._lock:
            return copy.deepcopy(self._tables)

    def set_language(self, language: str) -> None:
        """Set the active language.

        Unlike message lookup, setting the language does not fall back to
        ``config.default_language`` or ``config.fallback_language``: the
        requested language (or its primary subtag) must exist.

        Args:
            language: Language tag.

        Raises:
            LanguageNotFoundError: If the tag and its primary subtag are absent.
        """
        with self._lock:
            try:
                normalized = normalize_language_tag(language)
            except ValueError as exc:
                raise LanguageNotFoundError(language, self.languages) from exc

            candidates = [normalized]
            primary = normalized.split("-")[0]
            if primary != normalized:
                candidates.append(primary)

            for candidate in candidates:
                if candidate in self._tables:
                    self._current_language = candidate
                    return
                for available in self._tables:
                    if available.split("-")[0] == primary:
                        self._current_language = available
                        return
            raise LanguageNotFoundError(language, self.languages)

    @contextmanager
    def use_language(self, language: str) -> Iterator[None]:
        """Temporarily switch the active language.

        Args:
            language: Language tag.

        Yields:
            ``None`` inside the ``with`` block.

        Raises:
            LanguageNotFoundError: If the language is not available.
        """
        previous = self._current_language
        self.set_language(language)
        try:
            yield
        finally:
            self._current_language = previous

    def _fallback_chain(self, language: str) -> list[str]:
        """Build a deduplicated fallback chain for a language tag."""
        normalized = normalize_language_tag(language)
        chain = [normalized]
        primary = normalized.split("-")[0]
        if primary != normalized:
            chain.append(primary)

        if self.config.fallback_language is not None:
            try:
                fallback = normalize_language_tag(self.config.fallback_language)
            except ValueError:
                fallback = None
            if fallback is not None:
                chain.append(fallback)
                fallback_primary = fallback.split("-")[0]
                if fallback_primary != fallback:
                    chain.append(fallback_primary)

        chain.append(normalize_language_tag(self.config.default_language))
        return list(dict.fromkeys(chain))

    def _resolve_language(self, language: str) -> str | None:
        """Return the first existing language from the fallback chain."""
        chain = self._fallback_chain(language)
        for candidate in chain:
            if candidate in self._tables:
                return candidate
            primary = candidate.split("-")[0]
            for available in self._tables:
                if available.split("-")[0] == primary:
                    return available
        return None

    def _table_for(self, language: str, locale_name: str | None) -> dict[str, Any] | None:
        """Resolve the translation table for a language and optional bundle."""
        if locale_name is not None:
            locale = self.locales.get(locale_name)
            if locale is None:
                return None
            for candidate in self._fallback_chain(language):
                table = locale.get_items(candidate)
                if table is not None:
                    return table
            return None

        resolved = self._resolve_language(language)
        if resolved is None:
            return None
        return self._tables.get(resolved)

    @staticmethod
    def _lookup(table: Mapping[str, Any], key: str) -> tuple[bool, Any]:
        """Look up a key, supporting dotted paths into nested mappings."""
        if key in table:
            return True, table[key]
        if "." not in key:
            return False, None

        current: Any = table
        for part in key.split("."):
            if not isinstance(current, Mapping) or part not in current:
                return False, None
            current = current[part]
        return True, current

    def _pattern_for(self, table: Mapping[str, Any]) -> re.Pattern[str] | None:
        """Compile (and cache) the phrase-substitution pattern for a table."""
        cache_key = id(table)
        cached = self._patterns.get(cache_key)
        if cached is not None:
            return cached

        keys = sorted(
            (str(key) for key in table if isinstance(key, str) and key),
            key=len,
            reverse=True,
        )
        if not keys:
            return None

        alternation = "|".join(re.escape(key) for key in keys)
        pattern = re.compile(rf"(?<!\w)(?:{alternation})(?!\w)")
        self._patterns[cache_key] = pattern
        return pattern

    def _substitute_phrases(
        self,
        template: str,
        table: Mapping[str, Any],
        language: str,
        kwargs: dict[str, Any],
    ) -> tuple[str, int]:
        """Replace known keys inside a sentence with their translations."""
        pattern = self._pattern_for(table)
        if pattern is None:
            return template, 0

        replaced = False

        def replace(match: re.Match[str]) -> str:
            nonlocal replaced
            key = match.group(0)
            value = table.get(key)
            if isinstance(value, str):
                replaced = True
                return value
            if isinstance(value, dict):
                rendered = PluralFormatter.format_string(value, language=language, **kwargs)
                if rendered is not None:
                    replaced = True
                    return rendered
            return key

        result, count = pattern.subn(replace, template)
        return result, count if replaced else 0

    def _cache_key(
        self,
        key: str,
        locale_name: str | None,
        language: str,
        kwargs: Mapping[str, Any],
    ) -> str:
        """Build a cache key for a rendered message."""
        parameters = tuple(sorted((str(name), repr(value)) for name, value in kwargs.items()))
        return f"{language}|{locale_name or ''}|{key}|{parameters!r}"

    def _normalize_for_lookup(self, language: str, key: str) -> str | None:
        """Normalize a language tag or record a failed lookup."""
        try:
            return normalize_language_tag(language)
        except ValueError:
            if self.strict:
                raise LanguageNotFoundError(language, self.languages) from None
            self._missing.add((language, key))
            return None

    def _missing_result(self, language: str, key: str, kwargs: dict[str, Any]) -> str:
        """Record a missing key and return the fallback message."""
        self._missing.add((language, key))
        if self.strict:
            raise MissingTranslationError(key, language)
        return format_message(key, **kwargs)

    def _render(
        self,
        key: str,
        table: Mapping[str, Any],
        language: str,
        kwargs: dict[str, Any],
    ) -> str:
        """Render one key from a resolved table."""
        found, value = self._lookup(table, key)
        if found and isinstance(value, str):
            return format_message(value, **kwargs)
        if found and isinstance(value, dict):
            rendered = PluralFormatter.format_string(value, language=language, **kwargs)
            if rendered is None:
                return self._missing_result(language, key, kwargs)
            return rendered
        if found:
            raise FormattingError(
                f"Translation {key!r} for {language!r} has unsupported type {type(value).__name__}",
            )

        plain, substitutions = self._substitute_phrases(key, table, language, kwargs)
        if substitutions == 0:
            return self._missing_result(language, key, kwargs)
        return format_message(plain, **kwargs)

    def get(
        self,
        key: str,
        locale_name: str | None = None,
        language: str | None = None,
        **kwargs: Any,
    ) -> str:
        """Return a localized message.

        The lookup supports exact keys, dotted paths into nested mappings and
        the legacy behaviour where known keys inside a sentence are replaced by
        their translations.

        Args:
            key: Translation key, a dotted path or a phrase template.
            locale_name: Restrict the lookup to one bundle.
            language: Language tag.  Defaults to the active language and then
                to ``config.default_language``.
            **kwargs: Placeholder values and plural parameters.

        Returns:
            The rendered message.  In non-strict mode an unknown key is
            returned unchanged.

        Raises:
            LanguageNotFoundError: In strict mode, if the language is unknown.
            MissingTranslationError: In strict mode, if the key is missing.
            FormattingError: If a translation has an unsupported value type or
                a template cannot be formatted.
            MissingParameterError: If a placeholder value is missing.
        """
        with self._lock:
            selected_language = language or self.current_language
            normalized_language = self._normalize_for_lookup(selected_language, key)
            if normalized_language is None:
                return key

            table = self._table_for(normalized_language, locale_name)
            if table is None:
                self._missing.add((normalized_language, key))
                if self.strict:
                    raise LanguageNotFoundError(normalized_language, self.languages)
                return key

            cache = self.cache
            cache_key = (
                self._cache_key(key, locale_name, normalized_language, kwargs)
                if cache is not None
                else None
            )
            if cache is not None and cache_key is not None:
                hit = cache.get(cache_key, MISSING)
                if hit is not MISSING:
                    return cast("str", hit)

            result = self._render(key, table, normalized_language, kwargs)

            if cache is not None and cache_key is not None:
                cache.set(cache_key, result)
            return result

    def t(self, key: str, **kwargs: Any) -> str:
        """Return a message in the active language.

        Args:
            key: Translation key.
            **kwargs: Placeholder values.

        Returns:
            The rendered message.
        """
        return self.get(key, **kwargs)

    def translate(
        self,
        key: str,
        language_from: str = "auto",
        language_to: str | None = None,
        **kwargs: Any,
    ) -> str:
        """Translate arbitrary text with the configured backend.

        Args:
            key: Text to translate.
            language_from: Source language tag or ``"auto"``.
            language_to: Target language tag.  Defaults to the active language.
            **kwargs: Placeholder values applied to the translated text.

        Returns:
            The translated and formatted text.

        Raises:
            TranslatorUnavailableError: If no translator is configured.
            TranslationError: If the backend fails.
            LanguageNotFoundError: If ``language_to`` is invalid.
        """
        translator = self.config.translator
        if translator is None:
            raise TranslatorUnavailableError(
                "No translator configured; set `translator` in the config or "
                "pass a callable to Config",
            )

        target = language_to or self.current_language
        try:
            normalized_target = normalize_language_tag(target)
        except ValueError as exc:
            raise LanguageNotFoundError(target, self.languages) from exc

        provider = translator.value if isinstance(translator, TranslatorProviders) else translator
        try:
            translated = provider(language_from, normalized_target, key)
        except TranslationError:
            raise
        except Exception as exc:
            raise TranslationError(f"Translation failed: {exc}") from exc

        if not isinstance(translated, str):
            raise TranslationError(
                f"Translator returned {type(translated).__name__}, expected str",
            )
        return format_message(translated, **kwargs)

    def add_translations(
        self,
        language: str,
        translations: Mapping[str, Any],
        *,
        replace: bool = False,
    ) -> None:
        """Add or replace translations at runtime.

        Args:
            language: Language tag.
            translations: Mapping merged into the language table.
            replace: Replace the whole table instead of updating it.

        Raises:
            LanguageNotFoundError: If the tag is invalid.
        """
        try:
            normalized = normalize_language_tag(language)
        except ValueError as exc:
            raise LanguageNotFoundError(language, self.languages) from exc

        with self._lock:
            if replace or normalized not in self._tables:
                self._tables[normalized] = {}
            self._tables[normalized].update(translations)
            self._patterns.clear()
            if self.cache is not None:
                self.cache.clear()

    def add_locale_file(self, locale_file: str, short_name: str | None = None) -> None:
        """Load an additional locale file.

        Args:
            locale_file: File name inside the configured locale directory.
            short_name: Optional identifier; defaults to the file stem.

        Raises:
            DuplicateLocaleError: If the short name is already in use.
            InvalidLocaleDataError: If the file cannot be parsed.
        """
        with self._lock:
            locale = Locale(
                self.config.locale_path,
                locale_file,
                short_name,
                language=Path(locale_file).stem,
            )
            self._register_locale(locale)
            self._rebuild_tables()
            if self.cache is not None:
                self.cache.clear()

    def reload(self) -> None:
        """Reload every bundle from disk and rebuild the merged catalog."""
        with self._lock:
            for locale in self.locales.values():
                locale.storage.reload()
            self._rebuild_tables()
            self._missing.clear()
            if self.cache is not None:
                self.cache.clear()

    def __contains__(self, key: object) -> bool:
        """Return whether ``key`` exists in the active language."""
        with self._lock:
            table = self._table_for(self.current_language, None)
            if table is None:
                return False
            return self._lookup(table, str(key))[0]

    def __len__(self) -> int:
        """Return the number of available languages."""
        return len(self._tables)
