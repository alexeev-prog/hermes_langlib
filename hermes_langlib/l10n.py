"""Lightweight locale-aware formatting of numbers, percents and dates.

The helpers deliberately avoid a dependency on Babel.  They cover the
conventions of the languages most often used in hermes_langlib projects and
fall back to English for unknown languages.  Applications that need the full
CLDR database can combine hermes_langlib with Babel.

All functions are pure and never use the current time or timezone.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

DateStyle = Literal["short", "long"]


@dataclass(frozen=True, slots=True)
class NumberSymbols:
    """Decimal and grouping separators for a language."""

    decimal_separator: str
    group_separator: str


_NUMBER_SYMBOLS: dict[str, NumberSymbols] = {
    "ar": NumberSymbols(".", ","),
    "cs": NumberSymbols(",", "\u00a0"),
    "da": NumberSymbols(",", "."),
    "de": NumberSymbols(",", "."),
    "en": NumberSymbols(".", ","),
    "es": NumberSymbols(",", "."),
    "fi": NumberSymbols(",", "\u00a0"),
    "fr": NumberSymbols(",", "\u202f"),
    "he": NumberSymbols(".", ","),
    "hi": NumberSymbols(".", ","),
    "it": NumberSymbols(",", "."),
    "ja": NumberSymbols(".", ","),
    "ko": NumberSymbols(".", ","),
    "nl": NumberSymbols(",", "."),
    "no": NumberSymbols(",", "\u00a0"),
    "pl": NumberSymbols(",", "\u00a0"),
    "pt": NumberSymbols(",", "."),
    "ro": NumberSymbols(",", "."),
    "ru": NumberSymbols(",", "\u00a0"),
    "sk": NumberSymbols(",", "\u00a0"),
    "sv": NumberSymbols(",", "\u00a0"),
    "tr": NumberSymbols(",", "."),
    "uk": NumberSymbols(",", "\u00a0"),
    "zh": NumberSymbols(".", ","),
}

_ENGLISH_SYMBOLS = _NUMBER_SYMBOLS["en"]

_SHORT_DATE_PATTERNS: dict[str, str] = {
    "ar": "dmy",
    "cs": "dmy-dot",
    "da": "dmy-dot",
    "de": "dmy-dot",
    "en": "mdy",
    "es": "dmy",
    "fi": "dmy-dot",
    "fr": "dmy",
    "he": "dmy",
    "hi": "dmy",
    "it": "dmy",
    "ja": "iso",
    "ko": "iso",
    "nl": "dmy",
    "no": "dmy-dot",
    "pl": "dmy-dot",
    "pt": "dmy",
    "ro": "dmy-dot",
    "ru": "dmy-dot",
    "sk": "dmy-dot",
    "sv": "iso",
    "tr": "dmy-dot",
    "uk": "dmy-dot",
    "zh": "iso",
}

_MONTHS: dict[str, tuple[str, ...]] = {
    "de": (
        "Januar",
        "Februar",
        "März",
        "April",
        "Mai",
        "Juni",
        "Juli",
        "August",
        "September",
        "Oktober",
        "November",
        "Dezember",
    ),
    "en": (
        "January",
        "February",
        "March",
        "April",
        "May",
        "June",
        "July",
        "August",
        "September",
        "October",
        "November",
        "December",
    ),
    "es": (
        "enero",
        "febrero",
        "marzo",
        "abril",
        "mayo",
        "junio",
        "julio",
        "agosto",
        "septiembre",
        "octubre",
        "noviembre",
        "diciembre",
    ),
    "fr": (
        "janvier",
        "février",
        "mars",
        "avril",
        "mai",
        "juin",
        "juillet",
        "août",
        "septembre",
        "octobre",
        "novembre",
        "décembre",
    ),
    "it": (
        "gennaio",
        "febbraio",
        "marzo",
        "aprile",
        "maggio",
        "giugno",
        "luglio",
        "agosto",
        "settembre",
        "ottobre",
        "novembre",
        "dicembre",
    ),
    "pt": (
        "janeiro",
        "fevereiro",
        "março",
        "abril",
        "maio",
        "junho",
        "julho",
        "agosto",
        "setembro",
        "outubro",
        "novembro",
        "dezembro",
    ),
    "ru": (
        "января",
        "февраля",
        "марта",
        "апреля",
        "мая",
        "июня",
        "июля",
        "августа",
        "сентября",
        "октября",
        "ноября",
        "декабря",
    ),
    "uk": (
        "січня",
        "лютого",
        "березня",
        "квітня",
        "травня",
        "червня",
        "липня",
        "серпня",
        "вересня",
        "жовтня",
        "листопада",
        "грудня",
    ),
}

_LONG_DATE_LAYOUTS: dict[str, str] = {
    "de": "{day}. {month} {year}",
    "en": "{month} {day}, {year}",
    "es": "{day} de {month} de {year}",
    "fr": "{day} {month} {year}",
    "it": "{day} {month} {year}",
    "pt": "{day} de {month} de {year}",
    "ru": "{day} {month} {year}",
    "uk": "{day} {month} {year}",
}

_PERCENT_SPACE_LANGUAGES: frozenset[str] = frozenset(
    {"cs", "da", "de", "fi", "fr", "no", "pl", "ro", "ru", "sk", "sv", "uk"},
)

_ENGLISH_MONTHS = _MONTHS["en"]


def _primary_language(language: str) -> str:
    """Return the lower-cased primary subtag of a language tag."""
    return language.replace("_", "-").split("-")[0].strip().lower()


def _to_decimal(value: int | float | Decimal) -> Decimal:
    """Convert a numeric value to :class:`~decimal.Decimal`."""
    if isinstance(value, bool):
        raise TypeError("boolean values are not supported")
    if isinstance(value, Decimal):
        return value
    if isinstance(value, (int, float)):
        return Decimal(str(value))
    raise TypeError(f"expected int, float or Decimal, got {type(value).__name__}")


def _group_integer(digits: str, separator: str, size: int = 3) -> str:
    """Insert ``separator`` into ``digits`` from the right."""
    if len(digits) <= size:
        return digits
    chunks: list[str] = []
    end = len(digits)
    while end > 0:
        start = max(0, end - size)
        chunks.append(digits[start:end])
        end = start
    return separator.join(reversed(chunks))


def format_number(
    value: int | float | Decimal,
    language: str = "en",
    *,
    decimals: int | None = None,
    grouping: bool = True,
) -> str:
    """Format a number using the conventions of ``language``.

    Args:
        value: Number to format.
        language: BCP-47 language tag.
        decimals: Number of fractional digits.  When omitted, the value is
            rendered without additional rounding.
        grouping: Whether to insert thousands separators.

    Returns:
        The localized number.

    Raises:
        TypeError: If ``value`` is not an int, float or Decimal.
        ValueError: If ``decimals`` is negative.

    Examples:
        >>> format_number(1234567.5, "ru")
        '1 234 567,5'
        >>> format_number(1234.5, "en", decimals=2)
        '1,234.50'
    """
    if decimals is not None and decimals < 0:
        raise ValueError("decimals must be non-negative")

    number = _to_decimal(value)
    if not number.is_finite():
        return str(value)

    if decimals is not None:
        quantizer = Decimal(1).scaleb(-decimals)
        number = number.quantize(quantizer, rounding=ROUND_HALF_UP)

    symbols = _NUMBER_SYMBOLS.get(_primary_language(language), _ENGLISH_SYMBOLS)
    negative = number < 0
    text = format(abs(number), "f")
    integer_part, _, fractional_part = text.partition(".")

    if grouping:
        integer_part = _group_integer(integer_part, symbols.group_separator)

    rendered = integer_part
    if fractional_part:
        rendered += symbols.decimal_separator + fractional_part
    if negative:
        rendered = "-" + rendered
    return rendered


def format_percent(
    value: int | float | Decimal,
    language: str = "en",
    *,
    decimals: int = 0,
    grouping: bool = False,
) -> str:
    """Format a ratio as a percentage.

    Args:
        value: Ratio where ``1`` means 100%.
        language: BCP-47 language tag.
        decimals: Number of fractional digits.
        grouping: Whether to group the integer part.

    Returns:
        The localized percentage, for example ``"12,5 %"`` in Russian.

    Examples:
        >>> format_percent(0.125, "ru", decimals=1)
        '12,5 %'
    """
    number = _to_decimal(value) * 100
    rendered = format_number(number, language, decimals=decimals, grouping=grouping)
    primary = _primary_language(language)
    if primary in _PERCENT_SPACE_LANGUAGES:
        return rendered + "\u00a0%"
    return rendered + "%"


def format_date(value: date, language: str = "en", *, style: DateStyle = "short") -> str:
    """Format a date using the conventions of ``language``.

    Args:
        value: Date to format.  :class:`datetime.datetime` values are accepted
            and only their date part is used.
        language: BCP-47 language tag.
        style: ``"short"`` for a numeric date, ``"long"`` for a date with a
            spelled-out month.

    Returns:
        The formatted date.

    Raises:
        TypeError: If ``value`` is not a date.
        ValueError: If ``style`` is not ``"short"`` or ``"long"``.

    Examples:
        >>> from datetime import date
        >>> format_date(date(2026, 12, 7), "ru", style="long")
        '7 декабря 2026'
    """
    if not isinstance(value, date):
        raise TypeError(f"expected date, got {type(value).__name__}")
    if style not in ("short", "long"):
        raise ValueError(f"unsupported date style: {style!r}")

    primary = _primary_language(language)
    if style == "short":
        pattern = _SHORT_DATE_PATTERNS.get(primary, "mdy")
        if pattern == "iso":
            return f"{value.year:04d}-{value.month:02d}-{value.day:02d}"
        if pattern == "mdy":
            return f"{value.month:02d}/{value.day:02d}/{value.year:04d}"
        separator = "." if pattern == "dmy-dot" else "/"
        return f"{value.day:02d}{separator}{value.month:02d}{separator}{value.year:04d}"

    months = _MONTHS.get(primary, _ENGLISH_MONTHS)
    layout = _LONG_DATE_LAYOUTS.get(primary, "{month} {day}, {year}")
    return layout.format(day=value.day, month=months[value.month - 1], year=value.year)


def format_datetime(
    value: date,
    language: str = "en",
    *,
    style: DateStyle = "short",
    seconds: bool = False,
) -> str:
    """Format a date and time using the conventions of ``language``.

    English uses a 12-hour clock with ``AM``/``PM``; the other supported
    languages use a 24-hour clock.  Timezone-aware values are rendered in their
    own timezone without conversion.

    Args:
        value: Date or datetime to format.
        language: BCP-47 language tag.
        style: Date style forwarded to :func:`format_date`.
        seconds: Whether to include seconds.

    Returns:
        The formatted date and time.

    Examples:
        >>> from datetime import datetime
        >>> format_datetime(datetime(2026, 12, 7, 14, 5), "en")
        '12/07/2026, 02:05 PM'
    """
    if not isinstance(value, date):
        raise TypeError(f"expected date or datetime, got {type(value).__name__}")

    rendered_date = format_date(value, language, style=style)
    primary = _primary_language(language)

    if isinstance(value, datetime):
        hour, minute, second = value.hour, value.minute, value.second
    else:
        hour, minute, second = 0, 0, 0

    if primary == "en":
        suffix = "AM" if hour < 12 else "PM"
        hour_12 = hour % 12 or 12
        clock = f"{hour_12:02d}:{minute:02d}"
        if seconds:
            clock += f":{second:02d}"
        return f"{rendered_date}, {clock} {suffix}"

    clock = f"{hour:02d}:{minute:02d}"
    if seconds:
        clock += f":{second:02d}"
    return f"{rendered_date} {clock}"
