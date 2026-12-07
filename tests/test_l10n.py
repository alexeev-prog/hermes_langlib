"""Locale-aware formatting tests."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

import pytest
from hermes_langlib.l10n import (
    NumberSymbols,
    format_date,
    format_datetime,
    format_number,
    format_percent,
)

NBSP = "\u00a0"


def test_number_symbols_dataclass() -> None:
    symbols = NumberSymbols(",", ".")
    assert symbols.decimal_separator == ","
    assert symbols.group_separator == "."


@pytest.mark.parametrize(
    ("value", "language", "expected"),
    [
        (1234, "en", "1,234"),
        (1234567.5, "en", "1,234,567.5"),
        (1234567.5, "ru", f"1{NBSP}234{NBSP}567,5"),
        (1234.5, "de", "1.234,5"),
        (1234.5, "fr", "1\u202f234,5"),
        (1234.5, "unknown", "1,234.5"),
        (-1234, "en", "-1,234"),
        (0, "ru", "0"),
        (Decimal("10.50"), "en", "10.50"),
    ],
)
def test_format_number(value: int | float | Decimal, language: str, expected: str) -> None:
    assert format_number(value, language) == expected


def test_format_number_decimals_and_grouping() -> None:
    assert format_number(1234.5, "en", decimals=2) == "1,234.50"
    assert format_number(1234.5, "ru", decimals=0) == f"1{NBSP}235"
    assert format_number(1234.5, "en", grouping=False) == "1234.5"
    assert format_number(1234, "en", grouping=False) == "1234"


def test_format_number_non_finite() -> None:
    assert format_number(float("inf"), "en") == "inf"
    assert format_number(float("nan"), "ru") == "nan"


def test_format_number_invalid_input() -> None:
    with pytest.raises(TypeError):
        format_number(True, "en")
    with pytest.raises(TypeError):
        format_number("10", "en")  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="decimals"):
        format_number(1, "en", decimals=-1)


def test_format_percent() -> None:
    assert format_percent(0.125, "ru", decimals=1) == f"12,5{NBSP}%"
    assert format_percent(0.125, "en", decimals=1) == "12.5%"
    assert format_percent(1, "de") == f"100{NBSP}%"
    assert format_percent(12.5, "en") == "1250%"


@pytest.mark.parametrize(
    ("value", "language", "expected"),
    [
        (date(2026, 12, 7), "ru", "07.12.2026"),
        (date(2026, 12, 7), "en", "12/07/2026"),
        (date(2026, 12, 7), "de", "07.12.2026"),
        (date(2026, 12, 7), "fr", "07/12/2026"),
        (date(2026, 12, 7), "ja", "2026-12-07"),
        (date(2026, 12, 7), "unknown", "12/07/2026"),
        (datetime(2026, 12, 7, 14, 5), "ru", "07.12.2026"),
    ],
)
def test_format_date_short(value: date, language: str, expected: str) -> None:
    assert format_date(value, language) == expected


@pytest.mark.parametrize(
    ("value", "language", "expected"),
    [
        (date(2026, 12, 7), "ru", "7 декабря 2026"),
        (date(2026, 12, 7), "en", "December 7, 2026"),
        (date(2026, 12, 7), "de", "7. Dezember 2026"),
        (date(2026, 12, 7), "fr", "7 décembre 2026"),
        (date(2026, 12, 7), "es", "7 de diciembre de 2026"),
        (date(2026, 12, 7), "it", "7 dicembre 2026"),
        (date(2026, 12, 7), "pt", "7 de dezembro de 2026"),
        (date(2026, 12, 7), "uk", "7 грудня 2026"),
        (date(2026, 12, 7), "unknown", "December 7, 2026"),
        (date(2026, 1, 1), "ru", "1 января 2026"),
    ],
)
def test_format_date_long(value: date, language: str, expected: str) -> None:
    assert format_date(value, language, style="long") == expected


def test_format_date_invalid() -> None:
    with pytest.raises(TypeError):
        format_date("2026-12-07", "ru")  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="date style"):
        format_date(date(2026, 12, 7), "ru", style="full")  # type: ignore[arg-type]


def test_format_datetime_english_12_hour() -> None:
    assert format_datetime(datetime(2026, 12, 7, 14, 5), "en") == "12/07/2026, 02:05 PM"
    assert format_datetime(datetime(2026, 12, 7, 0, 0), "en") == "12/07/2026, 12:00 AM"
    assert format_datetime(datetime(2026, 12, 7, 12, 0), "en") == "12/07/2026, 12:00 PM"
    assert (
        format_datetime(datetime(2026, 12, 7, 14, 5, 9), "en", seconds=True)
        == "12/07/2026, 02:05:09 PM"
    )


def test_format_datetime_24_hour_and_date_only() -> None:
    assert format_datetime(datetime(2026, 12, 7, 14, 5), "ru") == "07.12.2026 14:05"
    assert (
        format_datetime(datetime(2026, 12, 7, 14, 5, 9), "ru", seconds=True)
        == "07.12.2026 14:05:09"
    )
    assert format_datetime(date(2026, 12, 7), "ru") == "07.12.2026 00:00"
    assert (
        format_datetime(date(2026, 12, 7), "en", style="long", seconds=True)
        == "December 7, 2026, 12:00:00 AM"
    )


def test_format_datetime_invalid() -> None:
    with pytest.raises(TypeError):
        format_datetime("2026-12-07", "ru")  # type: ignore[arg-type]
