.PHONY: up down build test fmt lint migrate examples

up:
	docker-compose up -d postgres redis
	@echo "Waiting for Postgres..."
	@sleep 3
	$(MAKE) migrate
	docker-compose up -d clawbigbrother clawbigbrother-worker

down:
	docker-compose down

build:
	docker-compose build

test:
	poetry run pytest tests/ -v

fmt:
	poetry run black src tests
	poetry run ruff check src tests --fix

lint:
	poetry run ruff check src tests
	poetry run mypy src

migrate:
	CLAWBB_DATABASE_URL_SYNC=postgresql://clawbb:clawbb@localhost:5432/clawbb poetry run alembic upgrade head

migrate-down:
	CLAWBB_DATABASE_URL_SYNC=postgresql://clawbb:clawbb@localhost:5432/clawbb poetry run alembic downgrade -1

examples:
	@echo "Run API first: make up or uvicorn clawbigbrother.main:app --reload"
	@bash examples/run_examples.sh
