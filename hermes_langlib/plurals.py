"""CLDR-inspired plural rules.

The library intentionally ships a compact, dependency-free subset of the CLDR
plural rules instead of the full database.  It covers the languages that are
most common in Russian-language projects and falls back to the English rule
(``one``/``other``) for everything else.

The public entry point is :func:`plural_category`; :func:`select_plural_form`
adds the standard ``category -> other`` fallback for message mappings.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping
from decimal import Decimal
from typing import Any, Literal

PluralCategory = Literal["zero", "one", "two", "few", "many", "other"]

PLURAL_CATEGORIES: frozenset[str] = frozenset({"zero", "one", "two", "few", "many", "other"})
"""All plural categories known to the library."""


def _fractional_digits(number: Decimal) -> int:
    """Return the number of fractional digits (CLDR operand ``v``)."""
    exponent = number.as_tuple().exponent
    return -exponent if isinstance(exponent, int) and exponent < 0 else 0


def _rule_one_other(integer: int, fraction: int) -> PluralCategory:
    return "one" if integer == 1 and fraction == 0 else "other"


def _rule_french(integer: int, fraction: int) -> PluralCategory:
    return "one" if integer in (0, 1) and fraction == 0 else "other"


def _rule_slavic(integer: int, fraction: int) -> PluralCategory:
    """Rule shared by Russian, Ukrainian and Belarusian."""
    if fraction:
        return "other"
    if integer % 10 == 1 and integer % 100 != 11:
        return "one"
    if 2 <= integer % 10 <= 4 and not 12 <= integer % 100 <= 14:
        return "few"
    return "many"


def _rule_polish(integer: int, fraction: int) -> PluralCategory:
    if fraction:
        return "other"
    if integer == 1:
        return "one"
    if 2 <= integer % 10 <= 4 and not 12 <= integer % 100 <= 14:
        return "few"
    return "many"


def _rule_czech(integer: int, fraction: int) -> PluralCategory:
    if fraction:
        return "other"
    if integer == 1:
        return "one"
    if 2 <= integer <= 4:
        return "few"
    return "other"


def _rule_arabic(integer: int, fraction: int) -> PluralCategory:
    if fraction:
        return "other"
    if integer == 0:
        return "zero"
    if integer == 1:
        return "one"
    if integer == 2:
        return "two"
    if 3 <= integer % 100 <= 10:
        return "few"
    if 11 <= integer % 100 <= 99:
        return "many"
    return "other"


def _rule_hebrew(integer: int, fraction: int) -> PluralCategory:
    if fraction:
        return "other"
    if integer == 1:
        return "one"
    if integer == 2:
        return "two"
    if integer != 0 and integer % 10 == 0:
        return "many"
    return "other"


def _rule_romanian(integer: int, fraction: int) -> PluralCategory:
    if fraction:
        return "few"
    if integer == 1:
        return "one"
    if integer == 0 or 2 <= integer % 100 <= 19:
        return "few"
    return "other"


def _rule_always_other(integer: int, fraction: int) -> PluralCategory:
    del integer, fraction
    return "other"


_RULES: dict[str, Callable[[int, int], PluralCategory]] = {
    "ar": _rule_arabic,
    "be": _rule_slavic,
    "cs": _rule_czech,
    "da": _rule_one_other,
    "de": _rule_one_other,
    "el": _rule_one_other,
    "en": _rule_one_other,
    "es": _rule_one_other,
    "et": _rule_one_other,
    "fi": _rule_one_other,
    "fr": _rule_french,
    "he": _rule_hebrew,
    "id": _rule_always_other,
    "it": _rule_one_other,
    "ja": _rule_always_other,
    "ko": _rule_always_other,
    "nl": _rule_one_other,
    "no": _rule_one_other,
    "pl": _rule_polish,
    "pt": _rule_one_other,
    "ro": _rule_romanian,
    "ru": _rule_slavic,
    "sk": _rule_czech,
    "sv": _rule_one_other,
    "th": _rule_always_other,
    "tr": _rule_one_other,
    "uk": _rule_slavic,
    "vi": _rule_always_other,
    "zh": _rule_always_other,
}

SUPPORTED_PLURAL_LANGUAGES: frozenset[str] = frozenset(_RULES)
"""Primary language subtags with an explicit plural rule."""


def _primary_language(language: str) -> str:
    """Return the lower-cased primary subtag of a language tag."""
    return language.replace("_", "-").split("-")[0].strip().lower()


def plural_category(count: int | float, language: str = "en") -> PluralCategory:
    """Return the CLDR plural category for ``count`` in ``language``.

    Negative values are treated by their absolute value, because natural
    language quantities are non-negative.  Non-finite values and unknown
    languages fall back to the English ``one``/``other`` rule.

    Args:
        count: Quantity used to select the plural form.
        language: BCP-47 language tag or its primary subtag.

    Returns:
        One of ``zero``, ``one``, ``two``, ``few``, ``many`` or ``other``.

    Raises:
        TypeError: If ``count`` is not an integer or a float.

    Examples:
        >>> plural_category(1, "ru")
        'one'
        >>> plural_category(11, "ru")
        'many'
        >>> plural_category(2.5, "ru")
        'other'
    """
    if isinstance(count, bool):
        count = int(count)
    if not isinstance(count, (int, float)):
        raise TypeError(f"count must be int or float, got {type(count).__name__}")

    if isinstance(count, float) and not math.isfinite(count):
        return "other"

    number = Decimal(str(count))
    integer = int(abs(number))
    fraction = _fractional_digits(number)
    rule = _RULES.get(_primary_language(language), _rule_one_other)
    return rule(integer, fraction)


def select_plural_form(
    forms: Mapping[str, Any],
    count: int | float,
    language: str = "en",
) -> str | None:
    """Select a plural message from ``forms`` using CLDR categories.

    The lookup tries the exact category first and then ``other``.  Legacy
    regex-based keys are handled by
    :class:`hermes_langlib.formatter.PluralFormatter`, not by this function.

    Args:
        forms: Mapping of plural categories to message templates.
        count: Quantity used to select the category.
        language: BCP-47 language tag.

    Returns:
        The selected template, or ``None`` when no suitable template exists.
    """
    category = plural_category(count, language)
    for key in (category, "other"):
        value = forms.get(key)
        if isinstance(value, str):
            return value
    return None
