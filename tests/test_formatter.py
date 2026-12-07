"""Message and plural formatting tests."""

from __future__ import annotations

import pytest
from hermes_langlib.exceptions import FormattingError, MissingParameterError
from hermes_langlib.formatter import PluralFormatter, format_message


def test_format_message_basic() -> None:
    assert format_message("Hello, {name}!", name="Ada") == "Hello, Ada!"


def test_format_message_conversion_and_spec() -> None:
    assert format_message("{value!r} {value:.2f}", value=1.234) == "1.234 1.23"


def test_format_message_escaped_braces() -> None:
    assert format_message("{{literal}}") == "{literal}"


def test_format_message_missing_parameter() -> None:
    with pytest.raises(MissingParameterError) as info:
        format_message("Hello, {name}!")
    assert isinstance(info.value, KeyError)
    assert info.value.parameter == "name"
    assert "name" in str(info.value)


def test_format_message_nested_key_error() -> None:
    with pytest.raises(MissingParameterError):
        format_message("{data[key]}", data={})


def test_format_message_positional_placeholder() -> None:
    with pytest.raises(FormattingError):
        format_message("Hello, {}!")


def test_format_message_index_error() -> None:
    with pytest.raises(FormattingError):
        format_message("{items[5]}", items=[1])


def test_format_message_attribute_error() -> None:
    with pytest.raises(FormattingError):
        format_message("{user.name}", user=object())


def test_format_message_invalid_spec() -> None:
    with pytest.raises(FormattingError):
        format_message("{value:invalid}", value=1)


def test_plural_categories_ru() -> None:
    forms = {
        "plural": "count",
        "zero": "нет",
        "one": "одно",
        "few": "несколько",
        "many": "много",
        "other": "дробное",
    }
    assert PluralFormatter.format_string(forms, language="ru", count=0) == "нет"
    assert PluralFormatter.format_string(forms, language="ru", count=1) == "одно"
    assert PluralFormatter.format_string(forms, language="ru", count=2) == "несколько"
    assert PluralFormatter.format_string(forms, language="ru", count=5) == "много"
    assert PluralFormatter.format_string(forms, language="ru", count=1.5) == "дробное"


def test_plural_categories_en_default_language() -> None:
    forms = {"plural": "count", "one": "one", "other": "other"}
    assert PluralFormatter.format_string(forms, count=1) == "one"
    assert PluralFormatter.format_string(forms, count=2) == "other"


def test_plural_legacy_regex_fallback() -> None:
    forms = {
        "plural": "count",
        "^0$": "none",
        "11": "eleven",
        "1$|1$": "one",
        "^(2|3|4)$|(2|3|4)$": "few",
        "other": "many",
    }
    assert PluralFormatter.format_string(forms, language="ru", count=0) == "none"
    assert PluralFormatter.format_string(forms, language="ru", count=1) == "one"
    assert PluralFormatter.format_string(forms, language="ru", count=11) == "eleven"
    assert PluralFormatter.format_string(forms, language="ru", count=22) == "few"
    assert PluralFormatter.format_string(forms, language="ru", count=46) == "many"
    assert PluralFormatter.format_string(forms, language="ru", count=100000001) == "one"


def test_plural_other_fallback() -> None:
    forms = {"plural": "count", "one": "one", "other": "other {count}"}
    assert PluralFormatter.format_string(forms, language="en", count=5) == "other 5"


def test_plural_non_mapping_value() -> None:
    assert PluralFormatter.format_string("plain string", count=1) is None


def test_plural_without_plural_marker() -> None:
    assert PluralFormatter.format_string({"one": "one"}, count=1) is None


def test_plural_with_empty_marker() -> None:
    assert PluralFormatter.format_string({"plural": ""}, count=1) is None
    assert PluralFormatter.format_string({"plural": 1}, count=1) is None


def test_plural_missing_count_parameter() -> None:
    with pytest.raises(MissingParameterError):
        PluralFormatter.format_string({"plural": "count", "other": "x"})


def test_plural_non_numeric_count() -> None:
    with pytest.raises(FormattingError):
        PluralFormatter.format_string({"plural": "count", "other": "x"}, count="abc")


def test_plural_count_from_string_and_bool() -> None:
    forms = {"plural": "count", "one": "one", "other": "other"}
    assert PluralFormatter.format_string(forms, count="1") == "one"
    assert PluralFormatter.format_string(forms, count=True) == "one"


def test_plural_skips_invalid_regex_and_non_string_forms() -> None:
    forms = {
        "plural": "count",
        "[unclosed": "broken",
        "one": 123,
        "other": "fallback",
    }
    assert PluralFormatter.format_string(forms, language="ru", count=2) == "fallback"


def test_plural_without_any_matching_form() -> None:
    forms = {"plural": "count", "one": "one"}
    assert PluralFormatter.format_string(forms, language="ru", count=5) is None


def test_plural_selected_template_missing_parameter() -> None:
    forms = {"plural": "count", "other": "Hello, {name}"}
    with pytest.raises(MissingParameterError):
        PluralFormatter.format_string(forms, count=5)


def test_plural_selected_template_invalid() -> None:
    forms = {"plural": "count", "other": "{}"}
    with pytest.raises(FormattingError):
        PluralFormatter.format_string(forms, count=5)
