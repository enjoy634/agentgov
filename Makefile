.PHONY: install dev lint format typecheck test check migrate sdk-check docker-up docker-down

install:
	uv sync

dev:
	uv run uvicorn agentgov.main:app --reload --port 8000

lint:
	uv run ruff check .
	uv run ruff format --check .

format:
	uv run ruff check --fix .
	uv run ruff format .

typecheck:
	uv run mypy src

test:
	uv run pytest

check: lint typecheck test

migrate:
	uv run alembic upgrade head

sdk-check:
	uv run --extra agent python scripts/check_sdk.py

docker-up:
	docker compose up --build

docker-down:
	docker compose down
