.PHONY: setup lint test build verify-install ci

setup:
	uv sync --locked --group dev

lint: setup
	uv run --no-sync ruff format --check src tests
	uv run --no-sync ruff check src tests
	uv run --no-sync mypy

test: setup
	mkdir -p reports
	uv run --no-sync pytest --junitxml=reports/junit.xml --cov=spoolarchy --cov-report=term-missing --cov-report=xml:reports/coverage.xml

build:
	uv lock --check
	uv build --no-sources

verify-install: build
	./scripts/verify-install.sh

ci:
	./scripts/ci.sh
