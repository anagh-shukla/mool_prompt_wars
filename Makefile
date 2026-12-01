.PHONY: up down logs seed nightly eval test bench tune lint security sbom

SHELL := /bin/bash

up:
	docker compose up -d --build

down:
	docker compose down

logs:
	docker compose logs -f

seed:
	cd pipeline && uv run mool-pipeline seed --rows 30000 --seed 42

nightly:
	cd pipeline && uv run mool-pipeline nightly

eval:
	cd pipeline && uv run mool-pipeline eval --out ../docs/eval-report.md

bench:
	cd pipeline && uv run mool-pipeline bench --rows 100000 --out ../docs/perf-report.md

tune:
	cd pipeline && uv run mool-pipeline tune

test:
	cd pipeline && uv run pytest --cov=mool_pipeline --cov-report=term-missing --cov-fail-under=80
	cd apps/api && uv run pytest --cov=mool_api --cov-report=term-missing --cov-fail-under=80
	cd apps/web && npm test

lint:
	cd pipeline && uv run ruff check . && uv run ruff format --check . && uv run mypy --strict src
	cd apps/api && uv run ruff check . && uv run ruff format --check . && uv run mypy --strict src
	cd apps/web && npm run lint && npm run typecheck

security:
	cd pipeline && uv run bandit -r src -ll
	cd apps/api && uv run bandit -r src -ll
	cd apps/web && npm audit --audit-level=high

sbom:
	cd pipeline && uv run cyclonedx-py environment -o ../sbom-pipeline.json
	cd apps/api && uv run cyclonedx-py environment -o ../sbom-api.json
