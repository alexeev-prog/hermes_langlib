"""Update checker tests."""

from __future__ import annotations

import json
from typing import Any
from urllib.error import URLError

import pytest
from hermes_langlib import updates
from hermes_langlib.updates import VersionInfo, check_for_update, parse_version


class FakeResponse:
    """Context manager mimicking ``urlopen``."""

    def __init__(self, payload: bytes) -> None:
        self.payload = payload

    def __enter__(self) -> FakeResponse:
        return self

    def __exit__(self, *args: object) -> None:
        del args

    def read(self) -> bytes:
        return self.payload


def _patch_payload(monkeypatch: pytest.MonkeyPatch, payload: Any) -> None:
    body = payload if isinstance(payload, bytes) else json.dumps(payload).encode()

    def fake_urlopen(url: str, timeout: float) -> FakeResponse:
        del url, timeout
        return FakeResponse(body)

    monkeypatch.setattr(updates, "urlopen", fake_urlopen)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("0.4.0", (0, 4, 0)),
        ("v1.2", (1, 2)),
        ("0.4.0rc1", (0, 4, 0)),
        ("invalid", (0,)),
        ("", (0,)),
    ],
)
def test_parse_version(raw: str, expected: tuple[int, ...]) -> None:
    assert parse_version(raw) == expected


def test_check_for_update_newer(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_payload(monkeypatch, {"info": {"version": "99.0.0"}})
    info = check_for_update()
    assert info is not None
    assert info.latest == "99.0.0"
    assert info.update_available is True
    assert isinstance(info, VersionInfo)


def test_check_for_update_same(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_payload(monkeypatch, {"info": {"version": "0.4.0"}})
    info = check_for_update()
    assert info is not None
    assert info.update_available is False


def test_check_for_update_older(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_payload(monkeypatch, {"info": {"version": "0.3.9"}})
    info = check_for_update()
    assert info is not None
    assert info.update_available is False


def test_check_for_update_malformed(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_payload(monkeypatch, b"not json")
    assert check_for_update() is None

    _patch_payload(monkeypatch, {"info": {}})
    assert check_for_update() is None


def test_check_for_update_network_error(monkeypatch: pytest.MonkeyPatch) -> None:
    def failing(url: str, timeout: float) -> FakeResponse:
        del url, timeout
        raise URLError("offline")

    monkeypatch.setattr(updates, "urlopen", failing)
    assert check_for_update() is None


def test_version_info_defaults() -> None:
    info = VersionInfo("0.4.0", "0.5.0", True)
    assert info.url == updates.PROJECT_URL
