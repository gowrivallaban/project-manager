.PHONY: local local-build down logs migrate seed test dev-build dev-up dev-down

# ── local mode (Docker Desktop) ──────────────────────────────────────────────
local:
	docker compose up

local-build:
	docker compose up --build

down:
	docker compose down

logs:
	docker compose logs -f backend

migrate:
	docker compose exec backend alembic upgrade head

seed:
	docker compose exec backend python -m app.seed

test:
	docker compose exec backend pytest -q

# ── dev mode (prod-like images, run locally for smoke-testing) ───────────────
dev-build:
	docker compose -f docker-compose.dev.yml build

dev-up:
	docker compose -f docker-compose.dev.yml up

dev-down:
	docker compose -f docker-compose.dev.yml down
