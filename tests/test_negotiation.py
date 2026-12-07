"""Language negotiation tests."""

from __future__ import annotations

import pytest
from hermes_langlib.negotiation import (
    match_language,
    negotiate_language,
    normalize_language_tag,
    parse_accept_language,
)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("ru", "ru"),
        ("RU_ru", "ru-RU"),
        ("EN-us", "en-US"),
        ("zh-hans-cn", "zh-Hans-CN"),
        ("en-US-x-private", "en-US-x-private"),
        ("  de  ", "de"),
    ],
)
def test_normalize_language_tag(raw: str, expected: str) -> None:
    assert normalize_language_tag(raw) == expected


@pytest.mark.parametrize("raw", ["", "   ", "1en", "en--US", "е"])
def test_normalize_invalid_tag(raw: str) -> None:
    with pytest.raises(ValueError, match=r"language tag|invalid language subtag"):
        normalize_language_tag(raw)


def test_parse_accept_language_order() -> None:
    parsed = parse_accept_language("ru-RU,ru;q=0.9,en;q=0.8")
    assert parsed == [("ru-RU", 1.0), ("ru", 0.9), ("en", 0.8)]


def test_parse_accept_language_wildcard_and_zero_quality() -> None:
    parsed = parse_accept_language("de;q=0,fr;q=0.5,*;q=0.1")
    assert parsed == [("fr", 0.5), ("*", 0.1)]


def test_parse_accept_language_invalid_quality_and_tag() -> None:
    parsed = parse_accept_language("bad--tag,en;q=oops,uk;q=2")
    assert parsed == [("en", 1.0), ("uk", 1.0)]


def test_parse_accept_language_deduplicates() -> None:
    assert parse_accept_language("en,en;q=0.5") == [("en", 1.0)]


def test_parse_accept_language_empty_items() -> None:
    assert parse_accept_language(" , ;q=0.5,") == []


def test_match_language_exact() -> None:
    assert match_language(["ru-RU", "en-US"], "ru-ru") == "ru-RU"


def test_match_language_primary() -> None:
    assert match_language(["ru-RU", "en-US"], "en-GB") == "en-US"
    assert match_language(["en-US", "ru-RU"], "ru") == "ru-RU"


def test_match_language_wildcard() -> None:
    assert match_language(["ru-RU", "en-US"], "*") == "ru-RU"


def test_match_language_no_match() -> None:
    assert match_language(["ru-RU"], "de-DE") is None
    assert match_language([], "ru") is None
    assert match_language(["ru-RU"], "bad--tag") is None


def test_match_language_skips_invalid_available() -> None:
    assert match_language(["bad--tag", "en-US"], "en") == "en-US"


def test_negotiate_language_header() -> None:
    assert negotiate_language(["ru-RU", "en-US"], "en-GB,en;q=0.9") == "en-US"
    assert negotiate_language(["ru-RU", "en-US"], "de-DE,en;q=0.9") == "en-US"


def test_negotiate_language_sequence() -> None:
    assert negotiate_language(["ru-RU", "en-US"], ["de", "ru"]) == "ru-RU"


def test_negotiate_language_defaults() -> None:
    assert negotiate_language(["ru-RU", "en-US"], None, default="en") == "en-US"
    assert negotiate_language(["ru-RU", "en-US"], None) == "ru-RU"
    assert negotiate_language(["ru-RU"], "de", default="fr") is None
    assert negotiate_language([], "ru") is None


def test_parse_accept_language_non_quality_parameter() -> None:
    assert parse_accept_language("en;level=1") == [("en", 1.0)]
    assert parse_accept_language("en;q=") == [("en", 1.0)]


def test_negotiate_language_default_not_matching() -> None:
    assert negotiate_language(["ru-RU"], None, default="de") == "ru-RU"


def test_negotiate_language_no_match_without_default() -> None:
    assert negotiate_language(["ru-RU"], ["de-DE", "fr-FR"]) is None


def test_negotiate_language_single_invalid_tag() -> None:
    assert negotiate_language(["ru-RU"], "bad--tag", default="ru") == "ru-RU"
