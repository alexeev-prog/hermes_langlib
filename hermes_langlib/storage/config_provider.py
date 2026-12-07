"""Reading and writing configuration and locale files.

JSON, TOML, YAML, INI and XML are supported for reading.  Writing (used by the
CLI export command) supports JSON, TOML and YAML.  All files are treated as
UTF-8 and every parser error is wrapped into a domain exception.
"""

from __future__ import annotations

import configparser
import sys
import xml.etree.ElementTree as ET
from abc import ABC, abstractmethod
from collections.abc import Mapping, Sequence
from contextlib import suppress
from pathlib import Path
from typing import Any

import orjson
import tomli_w
import yaml

if sys.version_info >= (3, 11):
    import tomllib
else:  # pragma: no cover - exercised on Python 3.10 only
    import tomli as tomllib

from hermes_langlib.exceptions import (
    ConfigError,
    ConfigFileNotFoundError,
    UnsupportedFormatError,
)
from hermes_langlib.storage.base import FileTypes

_EXTENSIONS: dict[str, FileTypes] = {
    "ini": FileTypes.INI,
    "json": FileTypes.JSON,
    "toml": FileTypes.TOML,
    "xml": FileTypes.XML,
    "yaml": FileTypes.YAML,
    "yml": FileTypes.YAML,
}


def get_file_extension(filename: str | Path) -> FileTypes | None:
    """Return the file type for ``filename``.

    Args:
        filename: File name or path.

    Returns:
        The detected :class:`~hermes_langlib.storage.base.FileTypes` member or
        ``None`` when the extension is missing or unknown.

    Examples:
        >>> get_file_extension("locales/default.json")
        <FileTypes.JSON: 'json'>
    """
    cleaned = str(filename).strip().lower()
    if "." not in cleaned:
        return None
    extension = cleaned.rsplit(".", 1)[1].strip()
    return _EXTENSIONS.get(extension)


def _read_text(path: Path) -> str:
    """Read a UTF-8 text file, wrapping filesystem errors."""
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise ConfigFileNotFoundError(f"Config file {str(path)!r} does not exist") from exc
    except (OSError, UnicodeDecodeError) as exc:
        raise ConfigError(f"Cannot read {str(path)!r}: {exc}") from exc


def _ensure_mapping(data: object, source: Path) -> dict[str, Any]:
    """Validate that parsed data is a string-keyed mapping."""
    if not isinstance(data, dict):
        raise ConfigError(f"{str(source)!r}: expected a mapping at the top level")
    return {str(key): value for key, value in data.items()}


def _expand_dotted_keys(mapping: Mapping[str, Any]) -> dict[str, Any]:
    """Expand dotted keys into nested dictionaries."""
    result: dict[str, Any] = {}
    for raw_key, raw_value in mapping.items():
        value = _expand_dotted_keys(raw_value) if isinstance(raw_value, Mapping) else raw_value
        parts = str(raw_key).split(".")
        target = result
        for part in parts[:-1]:
            child = target.get(part)
            if not isinstance(child, dict):
                child = {}
                target[part] = child
            target = child
        target[parts[-1]] = value
    return result


def _xml_element_to_value(element: ET.Element) -> Any:
    """Convert an XML element to a nested mapping of strings."""
    children = list(element)
    if not children:
        return (element.text or "").strip()

    value: dict[str, Any] = {}
    for child in children:
        child_value = _xml_element_to_value(child)
        existing = value.get(child.tag)
        if existing is None:
            value[child.tag] = child_value
        elif isinstance(existing, list):
            existing.append(child_value)
        else:
            value[child.tag] = [existing, child_value]
    return value


class AbstractConfig(ABC):
    """Abstract parser for one configuration file."""

    @abstractmethod
    def get_loaded_config(self) -> dict[str, Any]:
        """Return the parsed file content.

        Returns:
            A string-keyed mapping with the file data.
        """


class AbstractConfigFactory(ABC):
    """Factory interface for configuration parsers."""

    @abstractmethod
    def create_config(self) -> AbstractConfig:
        """Create a parser for the configured file.

        Returns:
            A parser instance.
        """


class JSONConfig(AbstractConfig):
    """JSON parser."""

    def __init__(self, config_path: str | Path) -> None:
        self.config_path = Path(config_path)

    def get_loaded_config(self) -> dict[str, Any]:
        """Parse the JSON file.

        Returns:
            The parsed mapping.

        Raises:
            ConfigError: If the file is not valid JSON or not a mapping.
        """
        try:
            data = orjson.loads(_read_text(self.config_path))
        except ValueError as exc:
            raise ConfigError(f"{str(self.config_path)!r}: invalid JSON: {exc}") from exc
        return _ensure_mapping(data, self.config_path)


class TOMLConfig(AbstractConfig):
    """TOML parser."""

    def __init__(self, config_path: str | Path) -> None:
        self.config_path = Path(config_path)

    def get_loaded_config(self) -> dict[str, Any]:
        """Parse the TOML file.

        Returns:
            The parsed mapping.

        Raises:
            ConfigError: If the file is not valid TOML or not a mapping.
        """
        try:
            data = tomllib.loads(_read_text(self.config_path))
        except tomllib.TOMLDecodeError as exc:
            raise ConfigError(f"{str(self.config_path)!r}: invalid TOML: {exc}") from exc
        return _ensure_mapping(data, self.config_path)


class INIConfig(AbstractConfig):
    """INI parser with dotted-key expansion."""

    def __init__(self, config_path: str | Path) -> None:
        self.config_path = Path(config_path)

    def get_loaded_config(self) -> dict[str, Any]:
        """Parse the INI file.

        Returns:
            The parsed mapping.  Keys from the ``DEFAULT`` section are placed
            at the top level; every other section becomes a nested mapping.

        Raises:
            ConfigError: If the file is not valid INI.
        """
        parser = configparser.ConfigParser(interpolation=None)
        try:
            parser.read_string(_read_text(self.config_path), source=str(self.config_path))
        except configparser.Error as exc:
            raise ConfigError(f"{str(self.config_path)!r}: invalid INI: {exc}") from exc

        data: dict[str, Any] = dict(parser.defaults())
        for section in parser.sections():
            data[section] = dict(parser.items(section))
        return _expand_dotted_keys(data)


class YAMLConfig(AbstractConfig):
    """YAML parser using the safe loader."""

    def __init__(self, config_path: str | Path) -> None:
        self.config_path = Path(config_path)

    def get_loaded_config(self) -> dict[str, Any]:
        """Parse the YAML file.

        Returns:
            The parsed mapping.

        Raises:
            ConfigError: If the file is not valid YAML or not a mapping.
        """
        try:
            data = yaml.safe_load(_read_text(self.config_path))
        except yaml.YAMLError as exc:
            raise ConfigError(f"{str(self.config_path)!r}: invalid YAML: {exc}") from exc
        return _ensure_mapping(data, self.config_path)


class XMLConfig(AbstractConfig):
    """XML parser.

    The root element is ignored; its children become top-level keys.
    """

    def __init__(self, config_path: str | Path) -> None:
        self.config_path = Path(config_path)

    def get_loaded_config(self) -> dict[str, Any]:
        """Parse the XML file.

        Returns:
            The parsed mapping.

        Raises:
            ConfigError: If the file is not well-formed XML or has no mapping
                structure.
        """
        try:
            root = ET.fromstring(_read_text(self.config_path))  # noqa: S314
        except ET.ParseError as exc:
            raise ConfigError(f"{str(self.config_path)!r}: invalid XML: {exc}") from exc
        return _ensure_mapping(_xml_element_to_value(root), self.config_path)


class ConfigFactory(AbstractConfigFactory):
    """Create a parser based on the file extension."""

    def __init__(self, config_path: str | Path) -> None:
        self.config_path = Path(config_path)
        self.ext = get_file_extension(self.config_path)

    def create_config(self) -> AbstractConfig:
        """Create the parser for the configured file.

        Returns:
            A concrete parser.

        Raises:
            UnsupportedFormatError: If the extension is not supported.
        """
        match self.ext:
            case FileTypes.JSON:
                return JSONConfig(self.config_path)
            case FileTypes.TOML:
                return TOMLConfig(self.config_path)
            case FileTypes.YAML:
                return YAMLConfig(self.config_path)
            case FileTypes.INI:
                return INIConfig(self.config_path)
            case FileTypes.XML:
                return XMLConfig(self.config_path)
            case _:
                raise UnsupportedFormatError(
                    f"Unsupported config format: {str(self.config_path)!r}. "
                    "Supported: .json, .toml, .yaml/.yml, .ini, .xml",
                )


def _select_section(
    data: dict[str, Any],
    section: str | Sequence[str] | None,
) -> dict[str, Any]:
    """Select a nested section from parsed data."""
    if section is None:
        return data

    parts = section.split(".") if isinstance(section, str) else list(section)
    current: Any = data
    for part in parts:
        if not isinstance(current, Mapping) or part not in current:
            raise ConfigError(f"Missing configuration section: {'.'.join(parts)!r}")
        current = current[part]

    if not isinstance(current, Mapping):
        raise ConfigError(f"Configuration section {'.'.join(parts)!r} is not a mapping")
    return {str(key): value for key, value in current.items()}


class ConfigurationProvider:
    """Load a configuration file and optionally select a section.

    Args:
        config_path: Path to the file.
        section: Optional dotted section path, for example
            ``"tool.hermes-langlib"`` in ``pyproject.toml``.
    """

    def __init__(
        self,
        config_path: str | Path,
        *,
        section: str | Sequence[str] | None = None,
    ) -> None:
        self.config_path = Path(config_path)
        self.ext = get_file_extension(self.config_path)
        self.factory = ConfigFactory(self.config_path)
        self.section = section

    def __call__(self) -> dict[str, Any]:
        """Load the file.

        Returns:
            The parsed mapping, narrowed to ``section`` when provided.

        Raises:
            ConfigError: If the file is malformed.
            UnsupportedFormatError: If the extension is not supported.
        """
        data = self.factory.create_config().get_loaded_config()
        return _select_section(data, self.section)


def load_data(
    filename: str | Path,
    *,
    section: str | Sequence[str] | None = None,
) -> dict[str, Any]:
    """Load a JSON, TOML, YAML, INI or XML mapping from ``filename``.

    Args:
        filename: Path to the file.
        section: Optional dotted section path.

    Returns:
        The parsed mapping.

    Raises:
        ConfigFileNotFoundError: If the file does not exist.
        ConfigError: If the file is malformed.
        UnsupportedFormatError: If the extension is not supported.
    """
    return ConfigurationProvider(filename, section=section)()


def dumps_data(
    data: Mapping[str, Any],
    file_type: FileTypes,
    *,
    indent: int = 2,
) -> str:
    """Serialize ``data`` to text.

    Args:
        data: Mapping to serialize.
        file_type: Target format.
        indent: Indentation for JSON.  Non-positive values produce compact
            JSON.

    Returns:
        The serialized document.

    Raises:
        UnsupportedFormatError: If the format cannot be written.
    """
    if file_type is FileTypes.JSON:
        option = orjson.OPT_INDENT_2 if indent > 0 else 0
        return orjson.dumps(dict(data), option=option).decode("utf-8") + "\n"
    if file_type is FileTypes.TOML:
        return tomli_w.dumps(dict(data))
    if file_type is FileTypes.YAML:
        return yaml.safe_dump(
            dict(data),
            allow_unicode=True,
            sort_keys=False,
            default_flow_style=False,
        )
    raise UnsupportedFormatError(
        f"Cannot serialize to {file_type.value!r}: writing supports .json, .toml and .yaml/.yml",
    )


def dump_data(
    data: Mapping[str, Any],
    filename: str | Path,
    *,
    indent: int = 2,
    file_type: FileTypes | None = None,
) -> Path:
    """Write ``data`` to ``filename`` atomically.

    JSON, TOML and YAML are supported.  The file is written to a temporary
    sibling and then replaced, so readers never observe a partially written
    file.

    Args:
        data: Mapping to serialize.
        filename: Destination path.
        indent: Indentation for JSON.  Non-positive values produce compact
            JSON.
        file_type: Explicit format.  When omitted the format is inferred from
            the file extension.

    Returns:
        The destination path.

    Raises:
        UnsupportedFormatError: If the format cannot be written.
        ConfigError: If the file cannot be written.
    """
    path = Path(filename)
    resolved_type = file_type if file_type is not None else get_file_extension(path)
    if resolved_type is None:
        raise UnsupportedFormatError(
            f"Cannot write {str(path)!r}: writing supports .json, .toml and .yaml/.yml",
        )

    content = dumps_data(data, resolved_type, indent=indent)
    temporary = path.with_name(f".{path.name}.tmp")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary.write_text(content, encoding="utf-8")
        temporary.replace(path)
    except OSError as exc:
        raise ConfigError(f"Cannot write {str(path)!r}: {exc}") from exc
    finally:
        with suppress(OSError):
            temporary.unlink(missing_ok=True)
    return path
