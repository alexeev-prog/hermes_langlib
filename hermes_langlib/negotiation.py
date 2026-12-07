"""Language negotiation utilities.

The helpers implement the practical subset of BCP-47 and RFC 4647 needed by
web applications: tag normalization, ``Accept-Language`` parsing and lookup
with a primary-subtag fallback.
"""

from __future__ import annotations

import re
from collections.abc import Sequence

_LANGUAGE_RE = re.compile(r"^[A-Za-z]{2,8}$")
_SUBTAG_RE = re.compile(r"^[A-Za-z0-9]{1,8}$")


def normalize_language_tag(tag: str) -> str:
    """Normalize a language tag to canonical case and ``-`` separators.

    Args:
        tag: Language tag such as ``ru_RU``, ``EN-us`` or ``zh-Hans-cn``.

    Returns:
        A tag in the form ``ru-RU``, ``en-US`` or ``zh-Hans-CN``.

    Raises:
        ValueError: If the tag is empty or contains an invalid subtag.

    Examples:
        >>> normalize_language_tag("ru_ru")
        'ru-RU'
        >>> normalize_language_tag("EN-us")
        'en-US'
    """
    cleaned = tag.strip().replace("_", "-")
    if not cleaned:
        raise ValueError("language tag must not be empty")

    parts = cleaned.split("-")
    if not _LANGUAGE_RE.match(parts[0]):
        raise ValueError(f"invalid language subtag: {parts[0]!r}")

    normalized = [parts[0].lower()]
    seen_script = False
    for part in parts[1:]:
        if not _SUBTAG_RE.match(part):
            raise ValueError(f"invalid language subtag: {part!r}")
        if len(part) == 4 and part.isalpha() and not seen_script:
            normalized.append(part.title())
            seen_script = True
        elif (len(part) == 2 and part.isalpha()) or (len(part) == 3 and part.isdigit()):
            normalized.append(part.upper())
        else:
            normalized.append(part.lower())
    return "-".join(normalized)


def _normalize_or_none(tag: str) -> str | None:
    """Normalize a tag, returning ``None`` for invalid values."""
    try:
        return normalize_language_tag(tag)
    except ValueError:
        return None


def parse_accept_language(header: str) -> list[tuple[str, float]]:
    """Parse an ``Accept-Language`` header into ranked language tags.

    Invalid tags are skipped, invalid quality values default to ``1.0`` and
    entries with ``q=0`` are excluded.  Ordering is stable for equal
    qualities.

    Args:
        header: Header value, for example ``"ru-RU,ru;q=0.9,en;q=0.8"``.

    Returns:
        A list of ``(tag, quality)`` pairs sorted by descending quality.

    Examples:
        >>> parse_accept_language("ru-RU,ru;q=0.9,en;q=0.8")[0]
        ('ru-RU', 1.0)
    """
    ranked: list[tuple[str, float]] = []
    seen: set[str] = set()

    for item in header.split(","):
        raw_tag, *parameters = item.split(";")
        tag = raw_tag.strip()
        if not tag:
            continue

        quality = 1.0
        for parameter in parameters:
            key, _, value = parameter.partition("=")
            if key.strip().lower() == "q" and value.strip():
                try:
                    quality = float(value.strip())
                except ValueError:
                    quality = 1.0
        quality = min(1.0, max(0.0, quality))
        if quality == 0.0:
            continue

        if tag != "*":
            normalized = _normalize_or_none(tag)
            if normalized is None:
                continue
            tag = normalized

        if tag in seen:
            continue
        seen.add(tag)
        ranked.append((tag, quality))

    ranked.sort(key=lambda pair: pair[1], reverse=True)
    return ranked


def _normalized_pairs(available: Sequence[str]) -> list[tuple[str, str]]:
    """Return valid ``(original, normalized)`` pairs from ``available``."""
    pairs: list[tuple[str, str]] = []
    for candidate in available:
        normalized = _normalize_or_none(candidate)
        if normalized is not None:
            pairs.append((candidate, normalized))
    return pairs


def match_language(available: Sequence[str], requested: str) -> str | None:
    """Match one requested tag against the available languages.

    Matching order: exact normalized tag, same primary subtag, wildcard.

    Args:
        available: Language tags supported by the application.
        requested: Requested tag or ``"*"``.

    Returns:
        The original entry from ``available`` or ``None`` when nothing matches.
    """
    if not available:
        return None
    if requested == "*":
        return available[0]

    try:
        normalized_requested = normalize_language_tag(requested)
    except ValueError:
        return None

    pairs = _normalized_pairs(available)
    for candidate, normalized in pairs:
        if normalized == normalized_requested:
            return candidate

    requested_primary = normalized_requested.split("-")[0]
    for candidate, normalized in pairs:
        if normalized.split("-")[0] == requested_primary:
            return candidate
    return None


def negotiate_language(
    available: Sequence[str],
    requested: str | Sequence[str] | None = None,
    *,
    default: str | None = None,
) -> str | None:
    """Choose the best available language for a request.

    Args:
        available: Language tags supported by the application.
        requested: One tag, a sequence of tags, or a raw ``Accept-Language``
            header.
        default: Fallback tag used when no requested language matches.

    Returns:
        The best matching entry from ``available``, or ``None``.

    Examples:
        >>> negotiate_language(["ru-RU", "en-US"], "en-GB,en;q=0.9")
        'en-US'
    """
    if not available:
        return None

    if requested is None:
        if default is not None:
            matched = match_language(available, default)
            if matched is not None:
                return matched
        return available[0]

    if isinstance(requested, str):
        if "," in requested or ";" in requested:
            candidates = [tag for tag, _ in parse_accept_language(requested)]
        else:
            candidates = [requested]
    else:
        candidates = list(requested)

    for candidate in candidates:
        matched = match_language(available, candidate)
        if matched is not None:
            return matched

    if default is not None:
        return match_language(available, default)
    return None
