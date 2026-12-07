"""Shared type aliases for the public API.

The aliases are intentionally permissive: locale files are user data and may
contain arbitrary nested mappings.  Runtime validation is performed by
:mod:`hermes_langlib.validation`.
"""

from __future__ import annotations

from typing import Any, TypeAlias

TranslationValue: TypeAlias = str | dict[str, Any]
"""A single translation value: either a message or a plural/regex mapping."""

TranslationTable: TypeAlias = dict[str, Any]
"""A mapping of translation keys to :data:`TranslationValue` objects."""

Catalog: TypeAlias = dict[str, dict[str, Any]]
"""A mapping of normalized language tags to translation tables."""
