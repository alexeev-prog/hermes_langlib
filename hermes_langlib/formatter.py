"""Message and plural formatting.

Two formatting layers are supported:

* :func:`format_message` performs strict ``str.format`` interpolation and
  raises :class:`~hermes_langlib.exceptions.MissingParameterError` for unknown
  placeholders instead of silently producing a broken message;
* :class:`PluralFormatter` selects a plural form using CLDR categories and
  still understands the legacy regex-based keys from hermes_langlib 0.3.
"""

from __future__ import annotations

import re
from abc import ABC, abstractmethod
from collections.abc import Mapping
from typing import Any

from hermes_langlib.exceptions import FormattingError, MissingParameterError
from hermes_langlib.plurals import PLURAL_CATEGORIES, plural_category
from hermes_langlib.types import TranslationValue

_LEGACY_SKIP_KEYS: frozenset[str] = PLURAL_CATEGORIES | {"plural"}


class _StrictMapping(dict[str, Any]):
    """Dictionary that raises a domain error for missing placeholders."""

    def __missing__(self, key: str) -> Any:
        raise MissingParameterError(key)


def format_message(template: str, /, **kwargs: Any) -> str:
    """Format a message template with strict placeholder checking.

    Args:
        template: Message containing ``str.format`` placeholders.
        **kwargs: Values substituted into the template.

    Returns:
        The formatted message.

    Raises:
        FormattingError: If the template syntax is invalid or a positional
            placeholder is used.
        MissingParameterError: If a named placeholder has no value.  The
            exception is also a :class:`KeyError` for backwards compatibility.

    Examples:
        >>> format_message("Hello, {name}!", name="Ada")
        'Hello, Ada!'
    """
    try:
        return template.format_map(_StrictMapping(kwargs))
    except MissingParameterError:
        raise
    except KeyError as exc:
        raise MissingParameterError(str(exc)) from exc
    except (AttributeError, IndexError, ValueError) as exc:
        raise FormattingError(f"Cannot format message {template!r}: {exc}") from exc


class BaseFormatter(ABC):
    """Abstract formatter interface."""

    @staticmethod
    @abstractmethod
    def format_string(value: TranslationValue, **kwargs: Any) -> str | None:
        """Format ``value`` using the supplied parameters.

        Args:
            value: Translation value to format.
            **kwargs: Formatting parameters.

        Returns:
            The formatted string or ``None`` when the value is not formattable.
        """


class PluralFormatter(BaseFormatter):
    """Select and format plural messages.

    The selection order is:

    1. an explicit ``zero`` form when the quantity is zero (a widely used
       override for languages whose CLDR rules have no ``zero`` category);
    2. an explicit CLDR category (``zero``, ``one``, ``two``, ``few``,
       ``many``, ``other``) for the requested language;
    3. legacy regex keys in declaration order (for hermes_langlib 0.3 data);
    4. the ``other`` form.

    The mapping must contain a ``plural`` key naming the quantity parameter,
    for example ``{"plural": "count", "one": "...", "other": "..."}``.
    """

    @staticmethod
    def format_string(
        value: TranslationValue,
        *,
        language: str | None = None,
        **kwargs: Any,
    ) -> str | None:
        """Select and format a plural form.

        Args:
            value: Plural mapping.  A plain string or a mapping without the
                ``plural`` key returns ``None``.
            language: Language tag used to choose the CLDR rule.  Defaults to
                English when omitted.
            **kwargs: Values substituted into the selected template.  The
                quantity parameter must be present.

        Returns:
            The formatted message or ``None`` when ``value`` is not a plural
            mapping.

        Raises:
            FormattingError: If the quantity parameter is not numeric or the
                selected template cannot be formatted.
            MissingParameterError: If the mapping declares a ``plural``
                parameter that is missing from ``kwargs``.
        """
        if not isinstance(value, Mapping):
            return None

        plural_name = value.get("plural")
        if not isinstance(plural_name, str) or not plural_name:
            return None

        if plural_name not in kwargs:
            raise MissingParameterError(plural_name)

        count = _coerce_count(kwargs[plural_name], plural_name)
        language_tag = language or "en"

        if count == 0:
            zero = value.get("zero")
            if isinstance(zero, str):
                return format_message(zero, **kwargs)

        category = plural_category(count, language_tag)
        selected = value.get(category)
        if isinstance(selected, str):
            return format_message(selected, **kwargs)

        legacy = _match_legacy(value, count)
        if legacy is not None:
            return format_message(legacy, **kwargs)

        other = value.get("other")
        if isinstance(other, str):
            return format_message(other, **kwargs)

        return None


def _coerce_count(raw: object, parameter: str) -> int | float:
    """Convert a plural quantity to a number or raise a domain error."""
    if isinstance(raw, bool):
        return int(raw)
    if isinstance(raw, (int, float)):
        return raw

    text = str(raw)
    try:
        return int(text)
    except ValueError:
        pass
    try:
        return float(text)
    except (TypeError, ValueError) as exc:
        raise FormattingError(
            f"Plural parameter {parameter!r} must be numeric, got {raw!r}",
        ) from exc


def _match_legacy(forms: Mapping[str, Any], count: int | float) -> str | None:
    """Return the first legacy regex template matching ``count``."""
    rendered = str(count)
    for pattern, template in forms.items():
        if pattern in _LEGACY_SKIP_KEYS or not isinstance(template, str):
            continue
        try:
            compiled = re.compile(pattern)
        except re.error:
            continue
        if compiled.search(rendered):
            return template
    return None
