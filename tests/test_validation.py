"""Catalog validation tests."""

from __future__ import annotations

from typing import Any

from hermes_langlib.validation import Issue, flatten_table, validate_catalog


def _codes(issues: list[Issue]) -> set[str]:
    return {issue.code for issue in issues}


def test_flatten_table() -> None:
    table = {
        "title": "T",
        "nested": {"a": "1", "b": {"c": "2"}},
        "mails": {"plural": "count", "other": "x"},
    }
    assert flatten_table(table) == {
        "title": "T",
        "nested.a": "1",
        "nested.b.c": "2",
        "mails": {"plural": "count", "other": "x"},
    }


def test_empty_catalog() -> None:
    issues = validate_catalog({})
    assert len(issues) == 1
    assert issues[0].code == "empty-catalog"


def test_clean_catalog() -> None:
    catalog = {
        "ru": {"title": "Заголовок", "greeting": "Привет, {name}"},
        "en": {"title": "Title", "greeting": "Hello, {name}"},
    }
    assert validate_catalog(catalog) == []


def test_missing_and_extra_keys() -> None:
    catalog = {
        "ru": {"title": "Заголовок", "extra": "Лишний"},
        "en": {"title": "Title", "only_en": "Only English"},
    }
    issues = validate_catalog(catalog, reference_language="en")
    assert "missing-translation" in _codes(issues)
    assert "extra-key" in _codes(issues)
    assert any(issue.severity == "error" for issue in issues)
    assert any(issue.severity == "warning" for issue in issues)


def test_placeholder_mismatch() -> None:
    catalog = {
        "ru": {"greeting": "Привет, {name}"},
        "en": {"greeting": "Hello, {user}"},
    }
    issues = validate_catalog(catalog)
    assert "placeholder-mismatch" in _codes(issues)


def test_empty_and_invalid_values() -> None:
    catalog = {
        "ru": {"empty": " ", "number": 1, "title": "T"},
        "en": {"empty": "", "number": 2, "title": "T"},
    }
    issues = validate_catalog(catalog)
    assert "empty-value" in _codes(issues)
    assert "invalid-value" in _codes(issues)


def test_invalid_template() -> None:
    catalog = {"ru": {"bad": "{unclosed", "title": "T"}, "en": {"bad": "x", "title": "T"}}
    issues = validate_catalog(catalog)
    assert "invalid-template" in _codes(issues)


def test_plural_validation() -> None:
    catalog = {
        "ru": {
            "ok": {"plural": "count", "one": "a", "other": "b"},
            "no_marker": {"one": "a"},
            "no_other": {"plural": "count", "one": "a"},
            "bad_plural": {"plural": 1, "other": "b"},
            "empty_plural": {"plural": "", "other": "b"},
            "bad_category": {"plural": "count", "one": 1, "other": "b"},
            "bad_regex": {"plural": "count", "[unclosed": "a", "other": "b"},
            "bad_pattern_value": {"plural": "count", "^1$": 1, "other": "b"},
            "bad_key": {"plural": "count", 1: "x", "other": "b"},
        },
        "en": {
            "ok": {"plural": "count", "one": "a", "other": "b"},
            "no_marker": {"one": "a"},
            "no_other": {"plural": "count", "one": "a"},
            "bad_plural": {"plural": 1, "other": "b"},
            "empty_plural": {"plural": "", "other": "b"},
            "bad_category": {"plural": "count", "one": 1, "other": "b"},
            "bad_regex": {"plural": "count", "[unclosed": "a", "other": "b"},
            "bad_pattern_value": {"plural": "count", "^1$": 1, "other": "b"},
            "bad_key": {"plural": "count", 1: "x", "other": "b"},
        },
    }
    issues = validate_catalog(catalog)
    codes = _codes(issues)
    assert "invalid-plural" in codes
    assert "missing-other" in codes
    assert "invalid-regex" in codes
    assert "invalid-value" in codes


def test_invalid_and_duplicate_languages() -> None:
    catalog: dict[str, dict[str, Any]] = {
        "bad tag": {"title": "x"},
        "ru": {"title": "a"},
        "RU": {"title": "b"},
    }
    issues = validate_catalog(catalog)
    codes = _codes(issues)
    assert "invalid-language" in codes
    assert "duplicate-language" in codes


def test_only_invalid_languages() -> None:
    issues = validate_catalog({"bad tag": {"title": "x"}})
    assert _codes(issues) == {"invalid-language"}


def test_invalid_reference_language() -> None:
    issues = validate_catalog({"ru": {"title": "T"}}, reference_language="bad tag")
    assert "invalid-language" in _codes(issues)


def test_missing_reference_language() -> None:
    issues = validate_catalog({"ru": {"title": "T"}}, reference_language="de")
    assert "missing-reference" in _codes(issues)


def test_explicit_reference_language() -> None:
    catalog = {"ru": {"title": "T"}, "en": {"title": "T", "extra": "x"}}
    issues = validate_catalog(catalog, reference_language="ru")
    assert _codes(issues) == {"extra-key"}


def test_positional_placeholder_is_not_a_named_placeholder() -> None:
    catalog = {"ru": {"pos": "{}"}, "en": {"pos": "{}"}}
    assert validate_catalog(catalog) == []


def test_issue_string() -> None:
    issue = Issue("missing", "error", "Key is missing", language="ru", key="title")
    assert str(issue) == "error: missing [ru] title: Key is missing"
    bare = Issue("empty", "warning", "Empty")
    assert str(bare) == "warning: empty: Empty"
