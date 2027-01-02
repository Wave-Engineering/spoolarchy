.PHONY: setup lint test build verify-install ci image verify-container check-config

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

check-config: setup
	uv run --no-sync spoolarchy check-config --config examples/spoolarchy.toml

image: verify-install
	uv export --locked --no-dev --no-emit-project --output-file dist/runtime.txt >/dev/null
	docker build --tag spoolarchy:beta-test .

verify-container: image
	bash scripts/verify-container.sh
