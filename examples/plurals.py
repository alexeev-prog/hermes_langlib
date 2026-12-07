"""Plural forms: CLDR categories, explicit zero and legacy regex keys."""

from __future__ import annotations

from pathlib import Path

from hermes_langlib import LocaleManager, load_config, plural_category

CONFIG = Path(__file__).parent / "data" / "config.toml"


def main() -> None:
    """Print plural categories and rendered messages."""
    i18n = LocaleManager(load_config(CONFIG))

    for count in (0, 1, 2, 5, 11, 21, 22, 25, 1.5):
        category = plural_category(count, "ru")
        print(f"{count:>4} {category:<5} {i18n.get('mails', count=count)}")

    print("\nEnglish:")
    for count in (0, 1, 2, 5):
        print(f"{count:>4} {i18n.get('mails', count=count, language='en-US')}")


if __name__ == "__main__":
    main()
