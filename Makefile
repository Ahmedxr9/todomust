.PHONY: up down logs api-test web-build migrate seed test

up:
	docker compose up --build

down:
	docker compose down

logs:
	docker compose logs -f api

migrate:
	cd backend && alembic upgrade head

seed:
	cd backend && python -m app.seed

api-test:
	cd backend && python -m pytest -q

web-build:
	cd frontend && npm run build

test: api-test web-build
