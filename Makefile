.PHONY: check fix lint format typecheck test test-all docs setup

# The Universal Developer Interface

check:
	@bash scripts/precommit.sh

fix:
	@bash scripts/precommit.sh --fix

lint:
	@uv run ruff format --check . && uv run ruff check .

format:
	@uv run ruff format .

typecheck:
	@uv run mypy src/

test:
	@uv run pytest tests/unit -m "not integration"

test-all:
	@uv run pytest tests/

docs:
	@uv run mkdocs serve

setup:
	@uv sync
	@echo "✅ LocalCents setup complete. Ready for development."
