"""Minimal hermes_langlib example."""

from __future__ import annotations

from pathlib import Path

from hermes_langlib import LocaleManager, load_config

CONFIG = Path(__file__).parent / "data" / "config.toml"


def main() -> None:
    """Load the example catalog and print a few messages."""
    i18n = LocaleManager(load_config(CONFIG))

    print(i18n.get("title"))
    print(i18n.get("greeting", name="Мир"))
    print(i18n.get("menu.file"))
    print(i18n.get("menu.edit.undo"))

    i18n.set_language("en")
    print(i18n.get("title"))
    print(i18n.get("greeting", name="Ada"))


if __name__ == "__main__":
    main()
