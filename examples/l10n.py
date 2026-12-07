"""Locale-aware numbers, percents, dates and times."""

from __future__ import annotations

from datetime import date, datetime

from hermes_langlib import format_date, format_datetime, format_number, format_percent


def main() -> None:
    """Print localized values for several languages."""
    for language in ("ru", "en", "de", "fr"):
        print(language)
        print("  number: ", format_number(1234567.5, language, decimals=2))
        print("  percent:", format_percent(0.125, language, decimals=1))
        print("  date:   ", format_date(date(2026, 12, 7), language, style="long"))
        print(
            "  time:   ",
            format_datetime(datetime(2026, 12, 7, 14, 5), language),
        )


if __name__ == "__main__":
    main()
