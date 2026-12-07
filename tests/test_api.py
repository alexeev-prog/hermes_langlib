"""Public API surface tests."""

from __future__ import annotations

import importlib
from pathlib import Path

import hermes_langlib
import pytest
from hermes_langlib import __version__, load_data


def test_version_matches_pyproject() -> None:
    pyproject = Path(__file__).parents[1] / "pyproject.toml"
    data = load_data(pyproject)
    assert __version__ == data["project"]["version"]


def test_exports_exist() -> None:
    for name in hermes_langlib.__all__:
        assert hasattr(hermes_langlib, name), name


def test_py_typed_marker() -> None:
    package_dir = Path(hermes_langlib.__file__).parent
    assert (package_dir / "py.typed").exists()


def test_import_has_no_side_effect_output(capsys: pytest.CaptureFixture[str]) -> None:
    importlib.reload(hermes_langlib)
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == ""
