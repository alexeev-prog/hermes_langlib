"""Plural rules tests."""

from __future__ import annotations

import pytest
from hermes_langlib.plurals import (
    SUPPORTED_PLURAL_LANGUAGES,
    plural_category,
    select_plural_form,
)


@pytest.mark.parametrize(
    ("count", "language", "expected"),
    [
        (1, "ru", "one"),
        (21, "ru", "one"),
        (101, "ru-RU", "one"),
        (11, "ru", "many"),
        (2, "ru", "few"),
        (22, "ru", "few"),
        (12, "ru", "many"),
        (0, "ru", "many"),
        (5, "ru", "many"),
        (-1, "ru", "one"),
        (1.5, "ru", "other"),
        (1.0, "ru", "other"),
        (1, "en", "one"),
        (0, "en", "other"),
        (2, "en", "other"),
        (1.5, "en", "other"),
        (1, "pl", "one"),
        (2, "pl", "few"),
        (5, "pl", "many"),
        (12, "pl", "many"),
        (22, "pl", "few"),
        (1.5, "pl", "other"),
        (1, "cs", "one"),
        (3, "cs", "few"),
        (5, "cs", "other"),
        (2.5, "cs", "other"),
        (0, "ar", "zero"),
        (1, "ar", "one"),
        (2, "ar", "two"),
        (3, "ar", "few"),
        (11, "ar", "many"),
        (103, "ar", "few"),
        (111, "ar", "many"),
        (100, "ar", "other"),
        (1.5, "ar", "other"),
        (1, "he", "one"),
        (1.5, "he", "other"),
        (2, "he", "two"),
        (10, "he", "many"),
        (3, "he", "other"),
        (0, "he", "other"),
        (0, "fr", "one"),
        (1, "fr", "one"),
        (2, "fr", "other"),
        (1, "ro", "one"),
        (0, "ro", "few"),
        (2, "ro", "few"),
        (19, "ro", "few"),
        (20, "ro", "other"),
        (1.5, "ro", "few"),
        (1, "ja", "other"),
        (1, "zh-Hans", "other"),
        (1, "unknown", "one"),
        (2, "unknown", "other"),
        (True, "en", "one"),
    ],
)
def test_plural_category(count: int | float, language: str, expected: str) -> None:
    assert plural_category(count, language) == expected


def test_non_finite_values() -> None:
    assert plural_category(float("inf"), "ru") == "other"
    assert plural_category(float("nan"), "ru") == "other"


def test_invalid_count_type() -> None:
    with pytest.raises(TypeError, match="count must be int or float"):
        plural_category("1", "ru")  # type: ignore[arg-type]


def test_supported_languages() -> None:
    assert "ru" in SUPPORTED_PLURAL_LANGUAGES
    assert "en" in SUPPORTED_PLURAL_LANGUAGES


def test_select_plural_form_exact_category() -> None:
    forms = {"one": "one", "few": "few", "many": "many", "other": "other"}
    assert select_plural_form(forms, 1, "ru") == "one"
    assert select_plural_form(forms, 2, "ru") == "few"
    assert select_plural_form(forms, 5, "ru") == "many"


def test_select_plural_form_falls_back_to_other() -> None:
    assert select_plural_form({"other": "other"}, 1, "ru") == "other"
    assert select_plural_form({"one": 1, "other": "other"}, 1, "ru") == "other"


def test_select_plural_form_without_forms() -> None:
    assert select_plural_form({}, 1, "ru") is None
    assert select_plural_form({"one": "one"}, 2, "ru") is None
