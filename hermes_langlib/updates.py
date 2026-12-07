"""Optional PyPI update check.

The check is never executed on import: hermes_langlib must not perform network
requests as a side effect of being imported.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from urllib.error import URLError
from urllib.request import urlopen

from hermes_langlib._version import __version__

PYPI_URL = "https://pypi.org/pypi/hermes_langlib/json"
PROJECT_URL = "https://pypi.org/project/hermes_langlib/"

_VERSION_RE = re.compile(r"^[vV]?(\d+(?:\.\d+)*)")


@dataclass(frozen=True, slots=True)
class VersionInfo:
    """Result of an update check.

    Args:
        current: Installed version.
        latest: Latest version published on PyPI.
        update_available: Whether ``latest`` is newer than ``current``.
        url: Project page.
    """

    current: str
    latest: str
    update_available: bool
    url: str = PROJECT_URL


def parse_version(version: str) -> tuple[int, ...]:
    """Parse the numeric prefix of a version string.

    Args:
        version: Version such as ``"0.4.0"``, ``"v1.2"`` or ``"0.4.0rc1"``.

    Returns:
        A tuple of integers.  Unparseable values produce ``(0,)``.

    Examples:
        >>> parse_version("0.4.0rc1")
        (0, 4, 0)
    """
    match = _VERSION_RE.match(version.strip())
    if match is None:
        return (0,)
    return tuple(int(part) for part in match.group(1).split("."))


def _is_newer(latest: tuple[int, ...], current: tuple[int, ...]) -> bool:
    """Compare versions after padding them to equal length."""
    length = max(len(latest), len(current))
    latest_padded = latest + (0,) * (length - len(latest))
    current_padded = current + (0,) * (length - len(current))
    return latest_padded > current_padded


def check_for_update(*, timeout: float = 3.0) -> VersionInfo | None:
    """Check PyPI for a newer release.

    This function performs a network request and must be called explicitly.

    Args:
        timeout: Request timeout in seconds.

    Returns:
        Version information, or ``None`` when PyPI is unreachable or returns
        malformed data.
    """
    try:
        with urlopen(PYPI_URL, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
        latest = str(payload["info"]["version"])
    except (URLError, OSError, ValueError, KeyError, TypeError):
        return None

    current = __version__
    return VersionInfo(
        current=current,
        latest=latest,
        update_available=_is_newer(parse_version(latest), parse_version(current)),
    )
