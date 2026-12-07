# Periodic Table

Python 3.10+ application built with Flet.

## Development

Run commands from this directory:

```bash
uv sync --group dev
uv run flet run
uv run pytest
uvx --with pytest-cov pytest --cov
uvx ruff check src tests
```

The root repository README contains the application overview and laboratory
engine documentation. The project-specific chemistry guide is in
`docs/chemical-engine.md`.
