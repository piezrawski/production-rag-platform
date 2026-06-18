.PHONY: run test lint format format-check db-up db-down migrate quality eval seed-demo

run:
	uv run uvicorn app.main:app --reload

test:
	uv run alembic upgrade head
	uv run pytest

lint:
	uv run ruff check .

format:
	uv run ruff format .
	uv run ruff check . --fix

format-check:
	uv run ruff format --check .

db-up:
	docker compose up -d

db-down:
	docker compose down

migrate:
	uv run alembic upgrade head

quality:
	uv run ruff format .
	uv run ruff check . --fix
	uv run ruff check .
	uv run alembic upgrade head
	uv run pytest

eval:
	uv run python -m evals.run_rag_eval

seed-demo:
	uv run alembic upgrade head
	uv run python -m scripts.seed_demo