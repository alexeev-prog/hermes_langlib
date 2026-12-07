"""CLI tests."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from hermes_langlib import cli
from hermes_langlib.cli import main
from hermes_langlib.storage.config_provider import TOMLConfig, load_data

RU = {"title": "Заголовок", "greeting": "Привет, {name}"}
EN = {"title": "Title", "greeting": "Hello, {name}"}


def _write_project(
    tmp_path: Path,
    ru: dict[str, Any] | None = None,
    en: dict[str, Any] | None = None,
) -> Path:
    locales = tmp_path / "locales"
    locales.mkdir()
    catalog = {
        "locales": {"ru": ["ru-RU"], "en": ["en-US"]},
        "ru": {"ru-RU": RU if ru is None else ru},
        "en": {"en-US": EN if en is None else en},
    }
    (locales / "default.json").write_text(json.dumps(catalog), encoding="utf-8")
    config = tmp_path / "config.toml"
    config.write_text(
        "\n".join(
            [
                'locale_directory = "locales"',
                'default_locale_file = "default.json"',
                'default_language = "ru-RU"',
            ],
        ),
        encoding="utf-8",
    )
    return config


def test_validate_clean(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    config = _write_project(tmp_path)
    assert main(["validate", str(config)]) == 0
    assert "0 error(s), 0 warning(s)" in capsys.readouterr().out


def test_validate_missing_translation(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    config = _write_project(tmp_path, en={"greeting": "Hello, {name}"})
    assert main(["validate", str(config)]) == 1
    out = capsys.readouterr().out
    assert "missing-translation" in out
    assert "title" in out


def test_validate_warnings_and_strict(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    config = _write_project(tmp_path, en={**EN, "extra": "Extra"})
    assert main(["validate", str(config)]) == 0
    assert "1 warning(s)" in capsys.readouterr().out
    assert main(["validate", str(config), "--strict"]) == 1
    capsys.readouterr()


def test_validate_reference_language(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    config = _write_project(tmp_path)
    assert main(["validate", str(config), "--language", "en-US"]) == 0
    capsys.readouterr()


def test_stats(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    config = _write_project(tmp_path)
    assert main(["stats", str(config)]) == 0
    out = capsys.readouterr().out
    assert "reference: ru-RU" in out
    assert "100.0%" in out


def test_stats_missing(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    config = _write_project(tmp_path, en={"greeting": "Hello, {name}"})
    assert main(["stats", str(config)]) == 0
    out = capsys.readouterr().out
    assert "en-US" in out
    assert "50.0%" in out


def test_missing(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    config = _write_project(tmp_path, en={"greeting": "Hello, {name}"})
    assert main(["missing", str(config)]) == 0
    assert "en-US\ttitle" in capsys.readouterr().out


def test_missing_none(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    config = _write_project(tmp_path)
    assert main(["missing", str(config)]) == 0
    assert "No missing translations" in capsys.readouterr().out


def test_locales(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    config = _write_project(tmp_path)
    assert main(["locales", str(config)]) == 0
    out = capsys.readouterr().out
    assert "en-US\t2" in out
    assert "ru-RU\t2" in out


def test_export_stdout_json(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    config = _write_project(tmp_path)
    assert main(["export", str(config)]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["ru-RU"]["title"] == "Заголовок"


def test_export_file_formats(tmp_path: Path) -> None:
    config = _write_project(tmp_path)
    for extension in ("json", "toml", "yaml"):
        output = tmp_path / f"catalog.{extension}"
        assert main(["export", str(config), "--output", str(output)]) == 0
        data = load_data(output)
        assert data["ru-RU"]["title"] == "Заголовок"


def test_export_explicit_format(tmp_path: Path) -> None:
    config = _write_project(tmp_path)
    output = tmp_path / "catalog.txt"
    assert main(["export", str(config), "--format", "toml", "--output", str(output)]) == 0
    data = TOMLConfig(output).get_loaded_config()
    assert data["ru-RU"]["title"] == "Заголовок"


def test_export_unsupported_suffix(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    config = _write_project(tmp_path)
    assert main(["export", str(config), "--output", str(tmp_path / "out.txt")]) == 2
    assert "Cannot infer output format" in capsys.readouterr().err


def test_config_error(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["locales", "missing.toml"]) == 2
    assert "error:" in capsys.readouterr().err


def test_no_command(capsys: pytest.CaptureFixture[str]) -> None:
    assert main([]) == 0
    assert "usage:" in capsys.readouterr().out


def test_version(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as info:
        main(["--version"])
    assert info.value.code == 0
    assert "0.4.0" in capsys.readouterr().out


def test_unknown_command() -> None:
    with pytest.raises(SystemExit) as info:
        main(["unknown"])
    assert info.value.code == 2


class EmptyManager:
    """Manager stub with an empty catalog."""

    def catalog(self) -> dict[str, dict[str, object]]:
        return {}


def test_stats_empty_catalog(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(cli, "_load_manager", lambda _args: EmptyManager())
    assert main(["stats", "unused"]) == 1
    assert "Catalog is empty" in capsys.readouterr().out


def test_missing_empty_catalog(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(cli, "_load_manager", lambda _args: EmptyManager())
    assert main(["missing", "unused"]) == 1
    assert "Catalog is empty" in capsys.readouterr().out
