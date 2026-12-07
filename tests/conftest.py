"""Shared pytest fixtures."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from hermes_langlib import Config, LocaleManager, load_config
from hermes_langlib.utils.patterns import Singleton

DATA_DIR = Path(__file__).parent / "data"


@pytest.fixture(autouse=True)
def _reset_singletons() -> Iterator[None]:
    """Reset singleton state between tests."""
    Singleton._instances.clear()
    yield
    Singleton._instances.clear()


@pytest.fixture
def data_dir() -> Path:
    """Return the directory with test fixtures."""
    return DATA_DIR


@pytest.fixture
def config_path() -> Path:
    """Return the main test configuration path."""
    return DATA_DIR / "config.toml"


@pytest.fixture
def config(config_path: Path) -> Config:
    """Return the main test configuration."""
    return load_config(config_path)


@pytest.fixture
def manager(config: Config) -> LocaleManager:
    """Return a manager built from the main test configuration."""
    return LocaleManager(config)
