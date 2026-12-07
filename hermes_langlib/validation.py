"""Catalog validation.

The validator is intentionally independent from :class:`LocaleManager`: it
accepts a plain ``{language: table}`` mapping, which makes it usable in tests,
CI and custom tooling.
"""

from __future__ import annotations

import re
import string
from dataclasses import dataclass
from typing import Any, Literal, cast

from hermes_langlib.negotiation import normalize_language_tag
from hermes_langlib.plurals import PLURAL_CATEGORIES

Severity = Literal["error", "warning"]


@dataclass(frozen=True, slots=True)
class Issue:
    """A single validation finding.

    Args:
        code: Stable machine-readable identifier.
        severity: ``"error"`` or ``"warning"``.
        message: Human-readable description.
        language: Language tag related to the issue.
        key: Translation key related to the issue.
    """

    code: str
    severity: Severity
    message: str
    language: str | None = None
    key: str | None = None

    def __str__(self) -> str:
        """Render the issue as a single line."""
        location = ""
        if self.language:
            location += f" [{self.language}]"
        if self.key:
            location += f" {self.key}"
        return f"{self.severity}: {self.code}{location}: {self.message}"


def flatten_table(table: dict[str, Any], prefix: str = "") -> dict[str, Any]:
    """Flatten nested translation tables into dotted keys.

    Mappings that contain a ``plural`` marker are treated as leaf values.

    Args:
        table: Translation table.
        prefix: Optional key prefix used by recursive calls.

    Returns:
        A flat mapping of dotted keys to values.
    """
    result: dict[str, Any] = {}
    for raw_key, value in table.items():
        key = str(raw_key)
        path = f"{prefix}.{key}" if prefix else key
        if isinstance(value, dict) and "plural" not in value:
            result.update(flatten_table(value, path))
        else:
            result[path] = value
    return result


def _placeholders(template: str) -> set[str] | None:
    """Return placeholder names, or ``None`` for an invalid template."""
    names: set[str] = set()
    try:
        parsed = string.Formatter().parse(template)
        for _, field_name, _, _ in parsed:
            if field_name is None:
                continue
            base = re.split(r"[.\[]", field_name, maxsplit=1)[0]
            if base:
                names.add(base)
    except ValueError:
        return None
    return names


def _normalize_catalog(
    catalog: dict[str, dict[str, Any]],
) -> tuple[dict[str, dict[str, Any]], list[Issue]]:
    """Normalize language keys and report invalid or duplicate tags."""
    normalized: dict[str, dict[str, Any]] = {}
    issues: list[Issue] = []
    for raw_language, table in catalog.items():
        try:
            language = normalize_language_tag(raw_language)
        except ValueError:
            issues.append(
                Issue(
                    "invalid-language",
                    "error",
                    f"Invalid language tag {raw_language!r}",
                    language=raw_language,
                ),
            )
            continue
        if language in normalized:
            issues.append(
                Issue(
                    "duplicate-language",
                    "error",
                    f"Language {language!r} is declared more than once",
                    language=language,
                ),
            )
            normalized[language].update(table)
            continue
        normalized[language] = dict(table)
    return normalized, issues


def _validate_plural(
    key: str,
    value: dict[str, Any],
    language: str,
) -> list[Issue]:
    """Validate a plural mapping."""
    issues: list[Issue] = []
    plural_name = value.get("plural")
    if not isinstance(plural_name, str) or not plural_name:
        issues.append(
            Issue(
                "invalid-plural",
                "error",
                "'plural' must be a non-empty string naming the count parameter",
                language=language,
                key=key,
            ),
        )

    if "other" not in value:
        issues.append(
            Issue(
                "missing-other",
                "warning",
                "Plural mapping has no 'other' fallback",
                language=language,
                key=key,
            ),
        )

    for form, template in cast("dict[object, Any]", value).items():
        if form == "plural":
            continue
        if not isinstance(form, str):
            issues.append(
                Issue(
                    "invalid-value",
                    "error",
                    f"Plural key {form!r} must be a string",
                    language=language,
                    key=key,
                ),
            )
            continue
        if form in PLURAL_CATEGORIES:
            if not isinstance(template, str):
                issues.append(
                    Issue(
                        "invalid-value",
                        "error",
                        f"Plural form {form!r} must be a string",
                        language=language,
                        key=key,
                    ),
                )
            continue
        if not isinstance(template, str):
            issues.append(
                Issue(
                    "invalid-value",
                    "error",
                    f"Plural pattern {form!r} must map to a string",
                    language=language,
                    key=key,
                ),
            )
            continue
        try:
            re.compile(form)
        except re.error as exc:
            issues.append(
                Issue(
                    "invalid-regex",
                    "error",
                    f"Invalid plural pattern {form!r}: {exc}",
                    language=language,
                    key=key,
                ),
            )
    return issues


def _validate_language(
    language: str,
    values: dict[str, Any],
    reference: str,
    reference_values: dict[str, Any],
) -> list[Issue]:
    """Validate one flattened language table against the reference."""
    issues: list[Issue] = []

    issues.extend(
        Issue(
            "missing-translation",
            "error",
            "Key is missing in this language",
            language=language,
            key=key,
        )
        for key in set(reference_values) - set(values)
    )
    issues.extend(
        Issue(
            "extra-key",
            "warning",
            "Key is not present in the reference language",
            language=language,
            key=key,
        )
        for key in set(values) - set(reference_values)
    )

    for key, value in values.items():
        if isinstance(value, dict):
            issues.extend(_validate_plural(key, value, language))
            continue
        if not isinstance(value, str):
            issues.append(
                Issue(
                    "invalid-value",
                    "error",
                    f"Value must be a string or a plural mapping, got {type(value).__name__}",
                    language=language,
                    key=key,
                ),
            )
            continue
        if not value.strip():
            issues.append(
                Issue(
                    "empty-value",
                    "warning",
                    "Translation is empty",
                    language=language,
                    key=key,
                ),
            )

        current = _placeholders(value)
        if current is None:
            issues.append(
                Issue(
                    "invalid-template",
                    "error",
                    "Message contains an invalid format string",
                    language=language,
                    key=key,
                ),
            )
            continue

        reference_value = reference_values.get(key)
        if isinstance(reference_value, str) and language != reference:
            expected = _placeholders(reference_value) or set()
            if current != expected:
                issues.append(
                    Issue(
                        "placeholder-mismatch",
                        "error",
                        "Placeholders differ from the reference language: "
                        f"{sorted(current)} != {sorted(expected)}",
                        language=language,
                        key=key,
                    ),
                )
    return issues


def validate_catalog(
    catalog: dict[str, dict[str, Any]],
    *,
    reference_language: str | None = None,
) -> list[Issue]:
    """Validate a merged translation catalog.

    Checks include missing and extra keys, placeholder consistency with the
    reference language, empty values, invalid value types and malformed plural
    mappings.

    Args:
        catalog: Mapping of language tags to translation tables.
        reference_language: Language used as the completeness baseline.  The
            first catalog entry is used when omitted.

    Returns:
        Issues sorted by language, key and code.  An empty list means the
        catalog is clean.
    """
    if not catalog:
        return [Issue("empty-catalog", "error", "Catalog is empty")]

    normalized, issues = _normalize_catalog(catalog)
    if not normalized:
        return sorted(issues, key=_issue_order)

    if reference_language is None:
        reference = next(iter(normalized))
    else:
        try:
            reference = normalize_language_tag(reference_language)
        except ValueError:
            issues.append(
                Issue(
                    "invalid-language",
                    "error",
                    f"Invalid reference language {reference_language!r}",
                    language=reference_language,
                ),
            )
            return sorted(issues, key=_issue_order)

    if reference not in normalized:
        issues.append(
            Issue(
                "missing-reference",
                "error",
                f"Reference language {reference!r} is not present in the catalog",
                language=reference,
            ),
        )
        return sorted(issues, key=_issue_order)

    flat: dict[str, dict[str, Any]] = {
        language: flatten_table(table) for language, table in normalized.items()
    }
    for language, values in flat.items():
        issues.extend(_validate_language(language, values, reference, flat[reference]))

    return sorted(issues, key=_issue_order)


def _issue_order(issue: Issue) -> tuple[str, str, str]:
    """Sort key for issues."""
    return (issue.language or "", issue.key or "", issue.code)
