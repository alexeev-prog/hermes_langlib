"""Locale storage tests."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from hermes_langlib.exceptions import InvalidLocaleDataError, LanguageNotFoundError
from hermes_langlib.storage.locale_store import LocaleStorage


def test_supported_locales(data_dir: Path) -> None:
    storage = LocaleStorage(data_dir / "locales" / "default.json")
    assert storage.get_supported_locales() == ["ru", "ru-RU", "en", "en-US"]
    assert storage.get_supported_locales(dictionary_for_default=True) == [
        {"ru": ["ru-RU"]},
        {"en": ["en-US"]},
    ]
    assert storage.supported_languages() == ["ru-RU", "en-US"]
    assert len(storage) == 2
    assert list(storage) == ["ru-RU", "en-US"]


def test_get_table(data_dir: Path) -> None:
    storage = LocaleStorage(data_dir / "locales" / "default.json")
    ru_table = storage.get_table("ru-RU")
    assert ru_table is not None
    assert ru_table["title"] == "Библиотека для интернационализации"
    ru_short = storage.get_table("RU_ru")
    assert ru_short is not None
    assert ru_short["title"] == "Библиотека для интернационализации"
    assert storage.get_table("ru") is None
    assert storage.get_table("de-DE") is None
    assert storage.get_table("bad--tag") is None
    en_table = storage["en-US"]
    assert en_table["title"] == "Internationalization library"


def test_getitem_unknown_language(data_dir: Path) -> None:
    storage = LocaleStorage(data_dir / "locales" / "default.json")
    with pytest.raises(LanguageNotFoundError) as info:
        assert storage["de-DE"]
    assert info.value.language == "de-DE"
    assert info.value.available == ("ru-RU", "en-US")
    assert "de-DE" in str(info.value)


def test_list_index(data_dir: Path) -> None:
    storage = LocaleStorage(data_dir / "locales" / "list-index.json")
    assert storage.get_supported_locales() == ["ru-RU", "en-US"]
    assert storage.supported_languages() == ["ru-RU", "en-US"]
    assert storage.get_table("ru-RU") == {"title": "Заголовок"}


def test_flat_storage(data_dir: Path) -> None:
    storage = LocaleStorage(data_dir / "locales" / "fr.json")
    assert storage.is_flat
    assert storage.get_supported_locales() == []
    assert storage.supported_languages() == []
    assert storage.get_table("anything") == {
        "title": "Titre",
        "only_french": "Seulement en français",
    }


def test_group_level_table(tmp_path: Path) -> None:
    path = tmp_path / "group.json"
    path.write_text(
        json.dumps({"locales": {"ru": ["ru-RU"]}, "ru": {"title": "X"}}),
        encoding="utf-8",
    )
    storage = LocaleStorage(path)
    assert storage.get_table("ru") == {"title": "X"}
    assert storage.get_table("ru-RU") == {"title": "X"}
    assert storage.get_table("de-DE") is None


def test_group_with_variants_is_not_a_table(tmp_path: Path) -> None:
    path = tmp_path / "group.json"
    path.write_text(
        json.dumps(
            {
                "locales": {"ru": ["ru-RU"]},
                "ru": {"ru-RU": {"title": "X"}},
            },
        ),
        encoding="utf-8",
    )
    storage = LocaleStorage(path)
    assert storage.get_table("ru") is None


def test_invalid_index_type(tmp_path: Path) -> None:
    path = tmp_path / "bad.json"
    path.write_text(json.dumps({"locales": "ru"}), encoding="utf-8")
    storage = LocaleStorage(path)
    with pytest.raises(InvalidLocaleDataError):
        storage.get_supported_locales()
    with pytest.raises(InvalidLocaleDataError):
        storage.supported_languages()
    with pytest.raises(InvalidLocaleDataError):
        storage.get_table("ru")


def test_invalid_variants_type(tmp_path: Path) -> None:
    path = tmp_path / "bad.json"
    path.write_text(
        json.dumps({"locales": {"ru": 1}, "ru": {}}),
        encoding="utf-8",
    )
    storage = LocaleStorage(path)
    with pytest.raises(InvalidLocaleDataError):
        storage.get_supported_locales()


def test_broken_file(data_dir: Path) -> None:
    with pytest.raises(InvalidLocaleDataError):
        LocaleStorage(data_dir / "locales" / "broken.json")


def test_missing_file(tmp_path: Path) -> None:
    with pytest.raises(InvalidLocaleDataError):
        LocaleStorage(tmp_path / "missing.json")


def test_reload(tmp_path: Path) -> None:
    path = tmp_path / "locale.json"
    path.write_text(
        json.dumps({"locales": {"ru": ["ru-RU"]}, "ru": {"ru-RU": {"t": "1"}}}), encoding="utf-8"
    )
    storage = LocaleStorage(path)
    assert storage.get_table("ru-RU") == {"t": "1"}

    path.write_text(
        json.dumps({"locales": {"ru": ["ru-RU"]}, "ru": {"ru-RU": {"t": "2"}}}), encoding="utf-8"
    )
    assert storage.get_table("ru-RU") == {"t": "1"}
    storage.reload()
    assert storage.get_table("ru-RU") == {"t": "2"}


def test_path_property(data_dir: Path) -> None:
    storage = LocaleStorage(data_dir / "locales" / "default.json")
    assert storage.path.name == "default.json"
    assert storage.load()["locales"] == {"ru": ["ru-RU"], "en": ["en-US"]}


def test_string_variants_and_duplicates(tmp_path: Path) -> None:
    path = tmp_path / "locale.json"
    path.write_text(
        json.dumps(
            {
                "locales": {"ru": "ru-RU", "en": ["bad--tag", "en-US", "en-US"]},
                "ru": {"ru-RU": {"title": "T"}},
                "en": {"en-US": {"title": "T"}},
            },
        ),
        encoding="utf-8",
    )
    storage = LocaleStorage(path)
    assert storage.supported_languages() == ["ru-RU", "en-US"]
    assert storage.get_supported_locales(dictionary_for_default=True) == [
        {"ru": ["ru-RU"]},
        {"en": ["bad--tag", "en-US", "en-US"]},
    ]


def test_group_table_is_not_a_mapping(tmp_path: Path) -> None:
    path = tmp_path / "locale.json"
    path.write_text(
        json.dumps({"locales": {"ru": ["ru-RU"]}, "ru": "broken"}),
        encoding="utf-8",
    )
    storage = LocaleStorage(path)
    assert storage.get_table("ru-RU") is None
    assert storage.get_table("ru") is None
