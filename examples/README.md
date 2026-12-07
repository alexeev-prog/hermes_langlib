# Examples

All examples read the catalog in `data/` and make no network requests.

```bash
uv run python examples/quickstart.py
uv run python examples/plurals.py
uv run python examples/l10n.py
uv run python examples/negotiation.py
uv run python examples/custom_backend.py
```

`custom_backend.py` shows how to plug any `(source, target, phrase) -> str`
callable into the library, which is also the recommended approach for tests.
