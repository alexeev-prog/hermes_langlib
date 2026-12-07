# Contributing

Thanks for your interest in hermes_langlib.

## Quick start

```bash
git clone https://github.com/alexeev-prog/hermes_langlib
cd hermes_langlib
uv sync --group dev --group docs
make check
```

`make check` runs Ruff, mypy `--strict` and the full test suite with 100% branch
coverage. `make format` applies automatic fixes. `make docs` builds the Sphinx
documentation with warnings treated as errors.

## Rules

- Every new behaviour needs a test; coverage below 100% fails CI.
- Tests must not use the network, the real clock or the process working
  directory. Use `tmp_path`, `monkeypatch` and fake clocks.
- Public APIs need Google-style docstrings and full type annotations.
- Keep runtime dependencies minimal and optional features lazy.
- Update `CHANGELOG.md` under `[Unreleased]` for user-visible changes.
- Add migration notes for breaking changes.

The full guide is in [`docs/contributing.rst`](docs/contributing.rst).
