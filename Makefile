COMPOSE ?= $(shell if docker compose version >/dev/null 2>&1; then echo 'docker compose'; else echo docker-compose; fi)
PYTHON ?= python3.12
ENV_FILE ?= .env
DC = $(COMPOSE) --env-file $(ENV_FILE)

export SUBJECT MODEL

.PHONY: workspace-init help init config up identity-config down logs status migrate lint test build smoke
help:
	@printf '%s\n' 'make init config up identity-config down logs status migrate lint test build smoke'

init:
	sh scripts/init.sh

config:
	$(DC) config --quiet

up:
	$(DC) up --build --wait
	$(MAKE) identity-config

identity-config:
	$(DC) exec -T keycloak bash -s < infra/keycloak/configure-web-client.sh

down:
	$(DC) down

logs:
	$(DC) logs --tail=100

status:
	$(DC) ps -a

migrate:
	$(DC) run --rm migration

lint:
	cd backend && $(PYTHON) -m ruff check . && $(PYTHON) -m mypy app migrations tests
	cd frontend && npm run typecheck

test:
	cd backend && $(PYTHON) -m pytest

build:
	$(DC) build

smoke:
	$(DC) exec -T api alembic current --check-heads
	$(PYTHON) scripts/smoke.py

workspace-init:
	@test -n "$$SUBJECT" || { echo "Usage: make workspace-init SUBJECT=<Keycloak subject> [MODEL=<installed Ollama tag>]"; exit 1; }
	$(DC) exec -T -e SUBJECT -e MODEL postgres psql -X -U aether -d aether -v ON_ERROR_STOP=1 < scripts/workspace-init.sql
