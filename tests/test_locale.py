"""Locale bundle and manager tests."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
from hermes_langlib.caching import InMemoryCache
from hermes_langlib.exceptions import (
    DuplicateLocaleError,
    FormattingError,
    InvalidLocaleDataError,
    LanguageNotFoundError,
    MissingParameterError,
    MissingTranslationError,
    TranslationError,
    TranslatorUnavailableError,
)
from hermes_langlib.locales import Locale, LocaleManager
from hermes_langlib.storage.base import Config
from hermes_langlib.translators.providers import TranslatorProviders

CATALOG: dict[str, Any] = {
    "locales": {"ru": ["ru-RU"], "en": ["en-US"]},
    "ru": {
        "ru-RU": {
            "title": "Заголовок",
            "greeting": "Привет, {name}!",
            "nested": {"file": "Файл"},
            "mails": {
                "plural": "count",
                "zero": "Нет писем",
                "one": "Одно письмо",
                "few": "Несколько писем",
                "many": "Много писем",
                "other": "Дробное",
            },
        }
    },
    "en": {
        "en-US": {
            "title": "Title",
            "greeting": "Hello, {name}!",
            "nested": {"file": "File"},
            "mails": {"plural": "count", "one": "One mail", "other": "Many mails"},
        }
    },
}


def _make_config(
    tmp_path: Path,
    catalog: dict[str, Any],
    *,
    default_language: str = "ru-RU",
    default_locale_file: str = "default.json",
    fallback_language: str | None = None,
) -> Config:
    locales = tmp_path / "locales"
    locales.mkdir(exist_ok=True)
    (locales / default_locale_file).write_text(json.dumps(catalog), encoding="utf-8")
    return Config(
        locale_directory=locales,
        default_locale_file=default_locale_file,
        default_language=default_language,
        fallback_language=fallback_language,
    )


def test_locale_constructor_and_path(data_dir: Path) -> None:
    locale = Locale(data_dir / "locales", "default.json")
    assert locale.short_name == "default"
    assert locale.path == data_dir / "locales" / "default.json"
    assert not locale.is_flat
    assert locale.languages == ["ru-RU", "en-US"]
    ru_table = locale.get_items("ru-RU")
    assert ru_table is not None
    assert ru_table["title"] == "Библиотека для интернационализации"
    ru_short = locale.get_items("ru")
    assert ru_short is not None
    assert ru_short["title"] == "Библиотека для интернационализации"
    assert locale.get_items("de") is None
    assert locale.get_items("bad--tag") is None
    assert locale.get_supported_locales() == ["ru", "ru-RU", "en", "en-US"]


def test_locale_custom_short_name(data_dir: Path) -> None:
    locale = Locale(data_dir / "locales", "default.json", "custom")
    assert locale.short_name == "custom"


def test_flat_locale(data_dir: Path) -> None:
    locale = Locale(data_dir / "locales", "fr.json")
    assert locale.is_flat
    assert locale.languages == ["fr"]
    assert locale.get_items("fr") == {
        "title": "Titre",
        "only_french": "Seulement en français",
    }
    assert locale.get_items("fr-CA") is not None
    assert locale.get_items("de") is None
    assert locale.get_items("bad--tag") is None


def test_flat_locale_with_language_hint(data_dir: Path) -> None:
    locale = Locale(data_dir / "locales", "fr.json", language="de-DE")
    assert locale.languages == ["de-DE"]
    assert locale.get_items("de") is not None


def test_flat_locale_invalid_hint(data_dir: Path) -> None:
    locale = Locale(data_dir / "locales", "fr.json", language="not a tag")
    assert locale.languages == []
    assert locale.get_items("fr") is None


def test_manager_basics(manager: LocaleManager) -> None:
    assert manager.languages == ["en-US", "ru-RU"]
    assert manager.current_language == "ru-RU"
    assert len(manager) == 2
    assert "title" in manager
    assert "missing" not in manager


def test_get_messages(manager: LocaleManager) -> None:
    assert manager.get("title") == "Библиотека для интернационализации"
    assert manager.get("title", "default", "ru-RU") == ("Библиотека для интернационализации")
    assert manager.get("title", language="en-US") == "Internationalization library"
    assert manager.get("greeting", name="Мир") == "Привет, Мир!"
    assert manager.get("nested.file") == "Файл"
    assert manager.get("title - {version}", version="1.0") == (
        "Библиотека для интернационализации - 1.0"
    )
    assert manager.t("title") == "Библиотека для интернационализации"


def test_get_plural(manager: LocaleManager) -> None:
    assert manager.get("mails", count=0) == "У вас нет писем"
    assert manager.get("mails", count=1) == "У вас 1 письмо"
    assert manager.get("mails", count=2) == "У вас 2 письма"
    assert manager.get("mails", count=5) == "У вас 5 писем"
    assert manager.get("mails", count=1.5) == "У вас 1.5 письма"
    assert manager.get("mails.", count=1) == "У вас 1 письмо."


def test_get_missing_returns_key(manager: LocaleManager) -> None:
    assert manager.get("unknown") == "unknown"
    assert ("ru-RU", "unknown") in manager.missing_keys
    manager.clear_missing()
    assert manager.missing_keys == frozenset()


def test_missing_lookups_reuse_pattern(manager: LocaleManager) -> None:
    assert manager.get("unknown-one") == "unknown-one"
    assert manager.get("unknown-two") == "unknown-two"
    assert manager.missing_keys == {("ru-RU", "unknown-one"), ("ru-RU", "unknown-two")}


def test_get_invalid_language_is_recorded(manager: LocaleManager) -> None:
    assert manager.get("title", language="bad--tag") == "title"
    assert ("bad--tag", "title") in manager.missing_keys


def test_get_unknown_language_uses_fallback(config: Config) -> None:
    manager = LocaleManager(config)
    assert manager.get("title", language="de-DE") == "Internationalization library"


def test_get_locale_name(manager: LocaleManager) -> None:
    assert manager.get("title", locale_name="default") == "Библиотека для интернационализации"
    assert manager.get("title", locale_name="unknown") == "title"


def test_get_plural_without_count(manager: LocaleManager) -> None:
    with pytest.raises(MissingParameterError):
        manager.get("mails")


def test_get_unsupported_value_type(tmp_path: Path) -> None:
    catalog = {
        "locales": {"ru": ["ru-RU"]},
        "ru": {"ru-RU": {"number": 42}},
    }
    manager = LocaleManager(_make_config(tmp_path, catalog))
    with pytest.raises(FormattingError, match="unsupported type"):
        manager.get("number")


def test_get_namespace_dict_is_missing_in_strict_mode(tmp_path: Path) -> None:
    catalog = {
        "locales": {"ru": ["ru-RU"]},
        "ru": {"ru-RU": {"namespace": {"key": "value"}}},
    }
    config = _make_config(tmp_path, catalog)
    manager = LocaleManager(config)
    assert manager.get("namespace") == "namespace"
    assert ("ru-RU", "namespace") in manager.missing_keys

    strict_manager = LocaleManager(config, strict=True)
    with pytest.raises(MissingTranslationError):
        strict_manager.get("namespace")


def test_strict_mode(tmp_path: Path) -> None:
    config = _make_config(tmp_path, CATALOG)
    manager = LocaleManager(config, strict=True)

    with pytest.raises(MissingTranslationError):
        manager.get("unknown")
    with pytest.raises(LanguageNotFoundError):
        manager.get("title", language="bad--tag")
    with pytest.raises(LanguageNotFoundError):
        manager.get("title", locale_name="nope")
    assert manager.get("title") == "Заголовок"


def test_set_language(manager: LocaleManager) -> None:
    manager.set_language("en")
    assert manager.current_language == "en-US"
    manager.set_language("ru-RU")
    assert manager.current_language == "ru-RU"

    with pytest.raises(LanguageNotFoundError):
        manager.set_language("de")
    with pytest.raises(LanguageNotFoundError):
        manager.set_language("bad--tag")


def test_use_language(manager: LocaleManager) -> None:
    with manager.use_language("en"):
        assert manager.get("title") == "Internationalization library"
    assert manager.get("title") == "Библиотека для интернационализации"


def test_catalog_is_a_copy(manager: LocaleManager) -> None:
    catalog = manager.catalog()
    catalog["ru-RU"]["title"] = "changed"
    assert manager.get("title") == "Библиотека для интернационализации"


def test_cache_hits(manager: LocaleManager) -> None:
    cache = InMemoryCache(ttl=100)
    cached_manager = LocaleManager(manager.config, cache=cache)
    assert cached_manager.get("title") == manager.get("title")
    assert cached_manager.get("title") == manager.get("title")
    assert cache.stats["hits"] == 1


def test_add_translations(manager: LocaleManager) -> None:
    manager.add_translations("ru-RU", {"extra": "Дополнительно"})
    assert manager.get("extra") == "Дополнительно"

    manager.add_translations("de-DE", {"extra": "Zusatz"})
    assert manager.get("extra", language="de-DE") == "Zusatz"

    manager.add_translations("ru-RU", {"only": "Один"}, replace=True)
    assert manager.get("extra") == "extra"
    assert manager.get("only") == "Один"

    with pytest.raises(LanguageNotFoundError):
        manager.add_translations("bad--tag", {})


def test_add_translations_invalidates_cache(manager: LocaleManager) -> None:
    cache = InMemoryCache(ttl=100)
    cached_manager = LocaleManager(manager.config, cache=cache)
    assert cached_manager.get("title") == "Библиотека для интернационализации"
    cached_manager.add_translations("ru-RU", {"title": "Новый заголовок"})
    assert cached_manager.get("title") == "Новый заголовок"


def test_add_locale_file_clears_cache(manager: LocaleManager) -> None:
    cache = InMemoryCache(ttl=100)
    cached_manager = LocaleManager(manager.config, cache=cache)
    assert cached_manager.get("title")
    assert cache.stats["size"] == 1
    cached_manager.add_locale_file("fr.json")
    assert cache.stats["size"] == 0


def test_reload_clears_cache(manager: LocaleManager) -> None:
    cache = InMemoryCache(ttl=100)
    cached_manager = LocaleManager(manager.config, cache=cache)
    assert cached_manager.get("title")
    assert cache.stats["size"] == 1
    cached_manager.reload()
    assert cache.stats["size"] == 0


def test_add_locale_file(manager: LocaleManager) -> None:
    manager.add_locale_file("fr.json")
    assert "fr" in manager.languages
    assert manager.get("only_french", language="fr") == "Seulement en français"

    with pytest.raises(DuplicateLocaleError):
        manager.add_locale_file("sub/default.json")


def test_duplicate_locale_in_constructor(config: Config) -> None:
    with pytest.raises(DuplicateLocaleError):
        LocaleManager(config, locales=["sub/default.json"])


def test_duplicate_identical_file_is_ignored(config: Config) -> None:
    manager = LocaleManager(config, locales=["default.json"])
    assert len(manager.locales) == 1


def test_default_language_must_exist(tmp_path: Path) -> None:
    catalog = {"locales": {"en": ["en-US"]}, "en": {"en-US": {"title": "Title"}}}
    config = _make_config(tmp_path, catalog, default_language="ru-RU")
    with pytest.raises(LanguageNotFoundError):
        LocaleManager(config)


def test_invalid_default_language(tmp_path: Path) -> None:
    catalog = {"locales": {"ru": ["ru-RU"]}, "ru": {"ru-RU": {"title": "T"}}}
    config = _make_config(tmp_path, catalog, default_language="bad tag")
    with pytest.raises(LanguageNotFoundError):
        LocaleManager(config)


def test_missing_default_file(tmp_path: Path) -> None:
    config = Config(
        locale_directory=tmp_path,
        default_locale_file="missing.json",
        default_language="ru-RU",
    )
    with pytest.raises(InvalidLocaleDataError):
        LocaleManager(config)


def test_flat_default_locale(tmp_path: Path) -> None:
    config = _make_config(
        tmp_path,
        {"title": "Titre"},
        default_language="fr",
        default_locale_file="fr.json",
    )
    manager = LocaleManager(config)
    assert manager.languages == ["fr"]
    assert manager.get("title") == "Titre"


def test_invalid_fallback_language_is_skipped(tmp_path: Path) -> None:
    config = _make_config(tmp_path, CATALOG, fallback_language="bad tag")
    manager = LocaleManager(config)
    assert manager.get("title", language="de") == "Заголовок"


def test_fallback_language_with_region(tmp_path: Path) -> None:
    config = _make_config(tmp_path, CATALOG, fallback_language="en-GB")
    manager = LocaleManager(config)
    assert manager.get("title", language="de") == "Title"


def test_incomplete_locale_index_is_skipped(tmp_path: Path) -> None:
    config = _make_config(tmp_path, CATALOG)
    (tmp_path / "locales" / "orphan.json").write_text(
        json.dumps({"locales": {"de": ["de-DE"]}}),
        encoding="utf-8",
    )
    manager = LocaleManager(config)
    manager.add_locale_file("orphan.json")
    assert "de-DE" not in manager.languages
    assert manager.get("title", language="de") == "Заголовок"


def test_group_level_locale_table(tmp_path: Path) -> None:
    catalog = {"locales": {"ru": ["ru-RU"]}, "ru": {"title": "Групповой"}}
    manager = LocaleManager(_make_config(tmp_path, catalog))
    assert manager.get("title") == "Групповой"


def test_table_with_only_empty_keys(tmp_path: Path) -> None:
    catalog = {"locales": {"ru": ["ru-RU"]}, "ru": {"ru-RU": {"": "empty"}}}
    manager = LocaleManager(_make_config(tmp_path, catalog))
    assert manager.get("missing") == "missing"


def test_phrase_with_non_string_value(tmp_path: Path) -> None:
    catalog = {
        "locales": {"ru": ["ru-RU"]},
        "ru": {"ru-RU": {"bad": 42, "ok": "ok"}},
    }
    manager = LocaleManager(_make_config(tmp_path, catalog))
    assert manager.get("bad word") == "bad word"
    assert ("ru-RU", "bad word") in manager.missing_keys


def test_phrase_with_unrenderable_plural(tmp_path: Path) -> None:
    catalog = {
        "locales": {"ru": ["ru-RU"]},
        "ru": {"ru-RU": {"plural_word": {"plural": "count", "one": "one"}}},
    }
    manager = LocaleManager(_make_config(tmp_path, catalog))
    assert manager.get("plural_word and more", count=5) == "plural_word and more"


def test_locale_name_without_default_language(tmp_path: Path) -> None:
    config = _make_config(tmp_path, CATALOG)
    (tmp_path / "locales" / "fr.json").write_text(
        json.dumps({"title": "Titre"}),
        encoding="utf-8",
    )
    manager = LocaleManager(config)
    manager.add_locale_file("fr.json")
    assert manager.get("title", locale_name="fr", language="ru") == "title"


def test_manager_without_tables(manager: LocaleManager) -> None:
    manager._tables.clear()
    assert manager.get("title") == "title"
    assert "title" not in manager


def test_reload(tmp_path: Path) -> None:
    config = _make_config(tmp_path, CATALOG)
    manager = LocaleManager(config)
    assert manager.get("title") == "Заголовок"

    updated = json.loads(json.dumps(CATALOG))
    updated["ru"]["ru-RU"]["title"] = "Новый заголовок"
    (tmp_path / "locales" / "default.json").write_text(json.dumps(updated), encoding="utf-8")
    assert manager.get("title") == "Заголовок"
    manager.reload()
    assert manager.get("title") == "Новый заголовок"


def test_translate_without_backend(tmp_path: Path) -> None:
    config = _make_config(tmp_path, CATALOG)
    manager = LocaleManager(config)
    with pytest.raises(TranslatorUnavailableError):
        manager.translate("hello")


def test_translate_with_callable(tmp_path: Path) -> None:
    def backend(source: str, target: str, phrase: str) -> str:
        return f"{source}->{target}: {phrase}"

    config = replace(_make_config(tmp_path, CATALOG), translator=backend)
    manager = LocaleManager(config)
    assert manager.translate("Hello {name}", "en", "ru", name="Ada") == "en->ru: Hello Ada"
    assert manager.translate("Hi", "en") == "en->ru-RU: Hi"


def test_translate_backend_error(tmp_path: Path) -> None:
    def failing(_source: str, _target: str, _phrase: str) -> str:
        raise RuntimeError("boom")

    config = replace(_make_config(tmp_path, CATALOG), translator=failing)
    manager = LocaleManager(config)
    with pytest.raises(TranslationError, match="Translation failed"):
        manager.translate("hello")


def test_translate_backend_translation_error_passthrough(tmp_path: Path) -> None:
    def failing(_source: str, _target: str, _phrase: str) -> str:
        raise TranslationError("backend said no")

    config = replace(_make_config(tmp_path, CATALOG), translator=failing)
    manager = LocaleManager(config)
    with pytest.raises(TranslationError, match="backend said no"):
        manager.translate("hello")


def test_translate_backend_returns_wrong_type(tmp_path: Path) -> None:
    def bad(_source: str, _target: str, _phrase: str) -> str:
        return 42  # type: ignore[return-value]

    config = replace(_make_config(tmp_path, CATALOG), translator=bad)
    manager = LocaleManager(config)
    with pytest.raises(TranslationError, match="expected str"):
        manager.translate("hello")


def test_translate_enum_backend(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class FakeTranslator:
        def __init__(self, source: str, target: str) -> None:
            self.source = source
            self.target = target

        def translate(self, phrase: str) -> str:
            return f"{self.source}->{self.target}: {phrase}"

    provider = TranslatorProviders.google.value
    monkeypatch.setattr(provider, "translator", FakeTranslator)

    config = replace(_make_config(tmp_path, CATALOG), translator=TranslatorProviders.google)
    manager = LocaleManager(config)
    assert manager.translate("hello", "en", "ru") == "en->ru: hello"


def test_translate_invalid_target(tmp_path: Path) -> None:
    def backend(_source: str, _target: str, phrase: str) -> str:
        return phrase

    config = replace(_make_config(tmp_path, CATALOG), translator=backend)
    manager = LocaleManager(config)
    with pytest.raises(LanguageNotFoundError):
        manager.translate("hello", "en", "bad--tag")
