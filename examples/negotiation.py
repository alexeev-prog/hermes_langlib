"""Language negotiation from an Accept-Language header."""

from __future__ import annotations

from hermes_langlib import negotiate_language, parse_accept_language

AVAILABLE = ["ru-RU", "en-US", "de-DE"]


def main() -> None:
    """Parse a header and choose the best available language."""
    header = "fr-FR,fr;q=0.9,en-GB;q=0.8,en;q=0.7"
    print("parsed:", parse_accept_language(header))
    print("chosen:", negotiate_language(AVAILABLE, header))

    print("default:", negotiate_language(AVAILABLE, None, default="de"))
    print("no match:", negotiate_language(AVAILABLE, "ja-JP"))


if __name__ == "__main__":
    main()
