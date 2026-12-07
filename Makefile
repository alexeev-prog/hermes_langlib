.PHONY: sync check lint types test format docs build clean

sync:
	uv sync --group dev --group docs

lint:
	uv run ruff check .
	uv run ruff format --check .

types:
	uv run mypy hermes_langlib tests

test:
	uv run pytest

check: lint types test

format:
	uv run ruff check --fix .
	uv run ruff format .

docs:
	uv run sphinx-build -W --keep-going -b html docs docs/_build/html

build:
	uv build

clean:
	rm -rf dist build .pytest_cache .mypy_cache .ruff_cache htmlcov coverage.xml docs/_build
