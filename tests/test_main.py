"""``python -m hermes_langlib`` entry-point test."""

from __future__ import annotations

import runpy
import sys
from pathlib import Path

import pytest


def test_module_entry_point(
    config_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(sys, "argv", ["hermes-langlib", "locales", str(config_path)])
    with pytest.raises(SystemExit) as info:
        runpy.run_module("hermes_langlib", run_name="__main__")
    assert info.value.code == 0
    assert "ru-RU" in capsys.readouterr().out
