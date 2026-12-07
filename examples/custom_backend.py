"""Custom translation backend without network access."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from hermes_langlib import LocaleManager, load_config

CONFIG = Path(__file__).parent / "data" / "config.toml"


def dictionary_backend(source: str, target: str, phrase: str) -> str:
    """Pretend to translate by tagging the phrase."""
    return f"[{source}->{target}] {phrase}"


def main() -> None:
    """Use a callable as the translation provider."""
    config = replace(load_config(CONFIG), translator=dictionary_backend)
    i18n = LocaleManager(config)

    print(i18n.translate("You have three new mails", "en", "ru"))
    print(i18n.translate("Hello, {name}!", "en", "ru", name="Ada"))


if __name__ == "__main__":
    main()
