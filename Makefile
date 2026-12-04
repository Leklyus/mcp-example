.PHONY: install lock run test lint format smoke clean

install:
	uv sync --extra dev

lock:
	uv lock

run:
	uv run python -m mcp_example

test:
	uv run pytest -q

lint:
	uv run ruff check src tests scripts

format:
	uv run ruff format src tests scripts

smoke:
	uv run python scripts/smoke_stdio.py

clean:
	rm -rf .pytest_cache .ruff_cache .mypy_cache build dist
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
