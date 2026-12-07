"""Configuration loading and file-format tests."""

from __future__ import annotations

from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest
from hermes_langlib.exceptions import (
    ConfigError,
    ConfigFileNotFoundError,
    UnsupportedFormatError,
    UnsupportedTranslatorError,
)
from hermes_langlib.storage.base import Config, FileTypes
from hermes_langlib.storage.config_provider import (
    ConfigurationProvider,
    dump_data,
    dumps_data,
    get_file_extension,
    load_data,
)
from hermes_langlib.storage.loader import (
    _resolve_translator,
    get_translation_provider,
    load_config,
)
from hermes_langlib.translators.providers import TranslatorProviders


@pytest.mark.parametrize("filename", ["config.json", "config.yaml", "config.ini", "config.xml"])
def test_load_config_formats(data_dir: Path, filename: str) -> None:
    config = load_config(data_dir / filename)
    assert config.default_language == "ru-RU"
    assert config.default_locale_file == "default.json"
    assert config.locale_path == (data_dir / "locales").resolve()
    assert config.translator is None


def test_load_config_toml(config_path: Path) -> None:
    config = load_config(config_path)
    assert config.default_language == "ru-RU"
    assert config.translator is TranslatorProviders.google
    assert config.fallback_language == "en"
    assert config.config_path == config_path.resolve()


def test_load_config_pyproject_section(data_dir: Path) -> None:
    config = load_config(
        data_dir / "config_pyproject.toml",
        section="tool.hermes-langlib",
    )
    assert config.default_language == "en-US"
    assert config.translator is TranslatorProviders.google


def test_load_config_absolute_locale_directory(tmp_path: Path) -> None:
    locales = tmp_path / "locales"
    locales.mkdir()
    config_path = tmp_path / "config.toml"
    config_path.write_text(
        "\n".join(
            [
                f'locale_directory = "{locales}"',
                'default_locale_file = "default.json"',
                'default_language = "ru-RU"',
            ],
        ),
        encoding="utf-8",
    )
    assert load_config(config_path).locale_path == locales


def test_load_config_fallback_must_be_string(tmp_path: Path) -> None:
    config_path = tmp_path / "config.toml"
    config_path.write_text(
        "\n".join(
            [
                'locale_directory = "locales"',
                'default_locale_file = "default.json"',
                'default_language = "ru-RU"',
                "fallback_language = 1",
            ],
        ),
        encoding="utf-8",
    )
    with pytest.raises(ConfigError, match="fallback_language"):
        load_config(config_path)


def test_resolve_translator_variants() -> None:
    assert _resolve_translator(None) is None
    assert _resolve_translator("") is None
    assert _resolve_translator(TranslatorProviders.google) is TranslatorProviders.google

    def backend(_source: str, _target: str, phrase: str) -> str:
        return phrase

    assert _resolve_translator(backend) is backend
    with pytest.raises(ConfigError, match="must be a provider name or a callable"):
        _resolve_translator(42)


def test_load_config_missing_file(tmp_path: Path) -> None:
    with pytest.raises(ConfigFileNotFoundError) as info:
        load_config(tmp_path / "missing.toml")
    assert isinstance(info.value, FileNotFoundError)
    assert isinstance(info.value, ConfigError)


def test_load_config_unsupported_format(tmp_path: Path) -> None:
    path = tmp_path / "config.txt"
    path.write_text("x", encoding="utf-8")
    with pytest.raises(UnsupportedFormatError):
        load_config(path)


def test_load_config_missing_required_keys(data_dir: Path) -> None:
    with pytest.raises(ConfigError, match="missing required keys"):
        load_config(data_dir / "config_missing.toml")


def test_load_config_bad_translator(data_dir: Path) -> None:
    with pytest.raises(ConfigError, match="Invalid translator"):
        load_config(data_dir / "config_bad_translator.toml")


def test_config_defaults_and_normalization() -> None:
    config = Config()
    assert config.locale_path == Path("locales")
    assert config.config_path is None
    assert config.default_language == "en"

    config = Config(config_file="a.toml", locale_directory="data")
    assert config.config_path == Path("a.toml")
    assert config.locale_path == Path("data")


def test_config_is_frozen(config: Config) -> None:
    with pytest.raises(FrozenInstanceError):
        config.default_language = "en"  # type: ignore[misc]


def test_config_rejects_empty_values() -> None:
    with pytest.raises(ConfigError):
        Config(default_locale_file="")
    with pytest.raises(ConfigError):
        Config(default_language=" ")
    with pytest.raises(ConfigError):
        Config(fallback_language=" ")


def test_get_translation_provider() -> None:
    assert get_translation_provider(None) is None
    assert get_translation_provider("") is None
    assert get_translation_provider("  ") is None
    for provider in TranslatorProviders:
        assert get_translation_provider(provider.name.upper()) is provider
    with pytest.raises(UnsupportedTranslatorError):
        get_translation_provider("unknown")


@pytest.mark.parametrize(
    ("filename", "expected"),
    [
        ("1.json", FileTypes.JSON),
        ("2.XML", FileTypes.XML),
        (" 3.TOML ", FileTypes.TOML),
        ("4.yaml", FileTypes.YAML),
        ("5.yml", FileTypes.YAML),
        ("5.ini", FileTypes.INI),
        ("no-extension", None),
        ("file.txt", None),
        (Path("dir/file.json"), FileTypes.JSON),
    ],
)
def test_get_file_extension(filename: str | Path, expected: FileTypes | None) -> None:
    assert get_file_extension(filename) is expected


def test_load_data_section(data_dir: Path) -> None:
    data = load_data(data_dir / "config_pyproject.toml", section="tool.hermes-langlib")
    assert data["default_language"] == "en-US"

    with pytest.raises(ConfigError, match="Missing configuration section"):
        load_data(data_dir / "config_pyproject.toml", section="tool.missing")

    with pytest.raises(ConfigError, match="is not a mapping"):
        load_data(data_dir / "config_pyproject.toml", section="project.name")


def test_load_data_missing_file(tmp_path: Path) -> None:
    with pytest.raises(ConfigFileNotFoundError):
        load_data(tmp_path / "missing.json")


def test_load_data_ini_dotted_keys(data_dir: Path) -> None:
    data = load_data(data_dir / "locales" / "ini-locale.ini")
    assert data["default_language"] == "ru-RU"
    assert data["mails"] == {
        "plural": "count",
        "one": "Одно письмо",
        "other": "Много писем",
    }


def test_load_data_yaml_and_xml_locales(data_dir: Path) -> None:
    yaml_data = load_data(data_dir / "locales" / "default.yaml")
    assert yaml_data["ru"]["ru-RU"]["title"] == "Заголовок"

    xml_data = load_data(data_dir / "locales" / "default.xml")
    assert xml_data == {"ru": {"ru-RU": {"title": "Заголовок"}}}


def test_load_data_xml_repeated_tags(tmp_path: Path) -> None:
    path = tmp_path / "repeated.xml"
    path.write_text(
        "<config><item>1</item><item>2</item><item>3</item></config>",
        encoding="utf-8",
    )
    assert load_data(path) == {"item": ["1", "2", "3"]}


def test_load_data_ini_section(tmp_path: Path) -> None:
    path = tmp_path / "config.ini"
    path.write_text("[hermes]\nlocale_directory=locales\n", encoding="utf-8")
    assert load_data(path) == {"hermes": {"locale_directory": "locales"}}


def test_read_errors(tmp_path: Path) -> None:
    directory = tmp_path / "dir.json"
    directory.mkdir()
    with pytest.raises(ConfigError, match="Cannot read"):
        load_data(directory)

    invalid = tmp_path / "invalid-utf8.json"
    invalid.write_bytes(b"\xff\xfe")
    with pytest.raises(ConfigError, match="Cannot read"):
        load_data(invalid)


@pytest.mark.parametrize(
    ("name", "content"),
    [
        ("invalid.json", '{"a":'),
        ("nonmapping.json", "[1, 2]"),
        ("invalid.toml", "key = "),
        ("invalid.yaml", "a: ["),
        ("nonmapping.yaml", "- a\n- b\n"),
        ("invalid.ini", "key=value\n"),
        ("invalid.xml", "<config>"),
    ],
)
def test_load_data_malformed(tmp_path: Path, name: str, content: str) -> None:
    path = tmp_path / name
    path.write_text(content, encoding="utf-8")
    with pytest.raises(ConfigError):
        load_data(path)


def test_provider_unsupported_format(tmp_path: Path) -> None:
    path = tmp_path / "file.txt"
    path.write_text("x", encoding="utf-8")
    with pytest.raises(UnsupportedFormatError):
        ConfigurationProvider(path)()


def test_dump_and_load_roundtrip(tmp_path: Path) -> None:
    data = {"ru": {"title": "Заголовок", "mails": {"plural": "count", "other": "много"}}}
    for extension in ("json", "toml", "yaml"):
        path = tmp_path / f"out.{extension}"
        written = dump_data(data, path)
        assert written == path
        assert load_data(path) == data


def test_dump_json_compact(tmp_path: Path) -> None:
    path = dump_data({"a": 1}, tmp_path / "compact.json", indent=0)
    assert "\n" not in path.read_text(encoding="utf-8").strip()


def test_dump_creates_parents(tmp_path: Path) -> None:
    path = dump_data({"a": 1}, tmp_path / "nested" / "out.json")
    assert path.exists()


def test_dump_unsupported(tmp_path: Path) -> None:
    with pytest.raises(UnsupportedFormatError):
        dump_data({"a": 1}, tmp_path / "out.txt")
    with pytest.raises(UnsupportedFormatError):
        dumps_data({"a": 1}, FileTypes.INI)


def test_dump_write_error(tmp_path: Path) -> None:
    blocker = tmp_path / "blocker"
    blocker.write_text("x", encoding="utf-8")
    with pytest.raises(ConfigError, match="Cannot write"):
        dump_data({"a": 1}, blocker / "out.json")
