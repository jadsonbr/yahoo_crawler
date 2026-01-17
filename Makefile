# =====================================
# Makefile - 100% uv
# =====================================

SRC := src
TESTS := tests

.PHONY: help sync lint lint-fix format type test pre-commit full clean

help:
	@echo "Targets:"
	@echo "  make sync        -> Sync dev dependencies"
	@echo "  make lint-fix    -> Fix imports (ruff I)"
	@echo "  make lint        -> Full ruff lint"
	@echo "  make format      -> Ruff formatter"
	@echo "  make type        -> Mypy type check"
	@echo "  make test        -> Pytest"
	@echo "  make pre-commit  -> Pre-commit on all files"
	@echo "  make full        -> Full quality gate (CI)"
	@echo "  make clean       -> Cleanup artifacts"

# -----------------------------
# Dependencies
# -----------------------------
sync:
	uv sync --dev

# -----------------------------
# Ruff
# -----------------------------
lint-fix:
	uv run ruff check --select I --fix $(SRC)

lint:
	uv run ruff check $(SRC)

format:
	uv run ruff format $(SRC)

# -----------------------------
# Typing / Tests
# -----------------------------
type:
	uv run mypy $(SRC)

test:
	uv run pytest $(TESTS)

# -----------------------------
# Meta
# -----------------------------
pre-commit:
	uv run pre-commit run --all-files

full: sync lint-fix lint format type test

# -----------------------------
# Cleanup
# -----------------------------
clean:
	rm -rf .mypy_cache .pytest_cache .ruff_cache .coverage htmlcov build dist *.egg-info __pycache__
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
