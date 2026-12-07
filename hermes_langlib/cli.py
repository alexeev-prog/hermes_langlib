"""Command-line interface for hermes_langlib.

The CLI is read-only except for the ``export`` command, which writes a
normalized catalog to JSON, TOML or YAML.  It is designed to run in CI: all
diagnostics go to stdout, errors to stderr, and the exit code reflects the
result.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable, Sequence
from pathlib import Path

from hermes_langlib import __version__
from hermes_langlib.exceptions import HermesLangLibError, UnsupportedFormatError
from hermes_langlib.locales import LocaleManager
from hermes_langlib.storage.base import FileTypes
from hermes_langlib.storage.config_provider import dump_data, dumps_data, get_file_extension
from hermes_langlib.storage.loader import load_config
from hermes_langlib.validation import Issue, flatten_table, validate_catalog


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser.

    Returns:
        A configured parser with all subcommands.
    """
    parser = argparse.ArgumentParser(
        prog="hermes-langlib",
        description="Validate, inspect and export hermes_langlib catalogs.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    subparsers = parser.add_subparsers(dest="command", metavar="COMMAND")

    def add_common(subparser: argparse.ArgumentParser) -> None:
        subparser.add_argument("config", help="path to the configuration file")
        subparser.add_argument(
            "--section",
            default=None,
            help="dotted section path, e.g. tool.hermes-langlib in pyproject.toml",
        )
        subparser.add_argument(
            "--language",
            dest="reference_language",
            default=None,
            help="reference language for comparisons",
        )

    validate_parser = subparsers.add_parser("validate", help="validate a catalog")
    add_common(validate_parser)
    validate_parser.add_argument(
        "--strict",
        action="store_true",
        help="treat warnings as errors",
    )

    add_common(subparsers.add_parser("stats", help="show translation coverage"))
    add_common(subparsers.add_parser("missing", help="list missing translations"))
    add_common(subparsers.add_parser("locales", help="list available languages"))

    export_parser = subparsers.add_parser("export", help="export the merged catalog")
    add_common(export_parser)
    export_parser.add_argument(
        "--format",
        choices=[item.value for item in (FileTypes.JSON, FileTypes.TOML, FileTypes.YAML)],
        default=None,
        help="output format (inferred from --output when omitted)",
    )
    export_parser.add_argument(
        "--output",
        default=None,
        help="output file; stdout is used when omitted",
    )

    return parser


def _load_manager(args: argparse.Namespace) -> LocaleManager:
    """Load a configuration and construct a manager."""
    config = load_config(args.config, section=args.section)
    return LocaleManager(config)


def _print_issues(issues: list[Issue]) -> None:
    """Print validation findings."""
    for issue in issues:
        print(issue)


def command_validate(args: argparse.Namespace) -> int:
    """Validate a catalog and report findings."""
    manager = _load_manager(args)
    issues = validate_catalog(
        manager.catalog(),
        reference_language=args.reference_language,
    )
    _print_issues(issues)

    errors = sum(1 for issue in issues if issue.severity == "error")
    warnings = len(issues) - errors
    print(f"\n{errors} error(s), {warnings} warning(s)")

    if errors or (args.strict and warnings):
        return 1
    return 0


def command_stats(args: argparse.Namespace) -> int:
    """Print per-language key counts and coverage."""
    manager = _load_manager(args)
    catalog = manager.catalog()
    if not catalog:
        print("Catalog is empty")
        return 1

    reference_language = args.reference_language or next(iter(catalog))
    reference_keys = set(flatten_table(catalog[reference_language]))
    total = len(reference_keys)

    print(f"reference: {reference_language}")
    print(f"{'language':<16}{'keys':>8}{'missing':>10}{'coverage':>12}")
    for language, table in catalog.items():
        keys = set(flatten_table(table))
        missing = len(reference_keys - keys)
        coverage = 100.0 if total == 0 else (total - missing) / total * 100
        print(f"{language:<16}{len(keys):>8}{missing:>10}{coverage:>11.1f}%")
    return 0


def command_missing(args: argparse.Namespace) -> int:
    """List keys missing in each language."""
    manager = _load_manager(args)
    catalog = manager.catalog()
    if not catalog:
        print("Catalog is empty")
        return 1

    reference_language = args.reference_language or next(iter(catalog))
    reference_keys = set(flatten_table(catalog[reference_language]))
    found = False
    for language, table in catalog.items():
        if language == reference_language:
            continue
        for key in sorted(reference_keys - set(flatten_table(table))):
            print(f"{language}\t{key}")
            found = True
    if not found:
        print("No missing translations")
    return 0


def command_locales(args: argparse.Namespace) -> int:
    """List available languages and key counts."""
    manager = _load_manager(args)
    catalog = manager.catalog()
    for language in sorted(catalog):
        print(f"{language}\t{len(flatten_table(catalog[language]))}")
    return 0


def _resolve_export_format(args: argparse.Namespace) -> FileTypes:
    """Choose the export format from the flag or the output suffix."""
    if args.format is not None:
        return FileTypes(args.format)
    if args.output is not None:
        inferred = get_file_extension(args.output)
        if inferred in (FileTypes.JSON, FileTypes.TOML, FileTypes.YAML):
            return inferred
        raise UnsupportedFormatError(
            f"Cannot infer output format from {args.output!r}; use --format",
        )
    return FileTypes.JSON


def command_export(args: argparse.Namespace) -> int:
    """Export the merged catalog."""
    manager = _load_manager(args)
    file_type = _resolve_export_format(args)
    catalog = manager.catalog()

    if args.output is None:
        sys.stdout.write(dumps_data(catalog, file_type))
        return 0

    destination = dump_data(catalog, Path(args.output), file_type=file_type)
    print(f"Wrote {destination}")
    return 0


_COMMANDS: dict[str, Callable[[argparse.Namespace], int]] = {
    "validate": command_validate,
    "stats": command_stats,
    "missing": command_missing,
    "locales": command_locales,
    "export": command_export,
}


def main(argv: Sequence[str] | None = None) -> int:
    """Run the CLI.

    Args:
        argv: Argument list.  ``None`` uses :data:`sys.argv`.

    Returns:
        Process exit code: ``0`` on success, ``1`` for validation failures and
        ``2`` for usage or configuration errors.
    """
    parser = build_parser()
    args = parser.parse_args(argv)
    command = getattr(args, "command", None)
    if command is None:
        parser.print_help()
        return 0

    handler = _COMMANDS.get(str(command))
    if handler is None:  # pragma: no cover - argparse guarantees valid commands
        parser.error(f"unknown command: {command}")

    try:
        result: int = handler(args)
    except HermesLangLibError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return result
