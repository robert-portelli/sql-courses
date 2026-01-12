# Makefile - sql-course (Docker Compose)

COMPOSE ?= docker compose
APP ?= app
DB ?= db

.PHONY: help up down restart logs status shell python test cov dbsh reset-db tree

help:
	@echo ""
	@echo "sql-course targets:"
	@echo "  make up        Start services in background (build if needed)"
	@echo "  make down      Stop services"
	@echo "  make restart   Rebuild/restart services"
	@echo "  make logs      Follow logs"
	@echo "  make status    Show container status"
	@echo "  make shell     Open a shell in the app container"
	@echo "  make python    Run python in the app container"
	@echo "  make test      Run pytest"
	@echo "  make cov       Run pytest with coverage (project-wide)"
	@echo "  make dbsh      Open psql in the db container"
	@echo "  make reset-db  Wipe the database volume and start fresh"
	@echo "  make tree      Show project structure"
	@echo ""

up:
	$(COMPOSE) up -d --build

down:
	$(COMPOSE) down

restart:
	$(COMPOSE) down
	$(COMPOSE) up -d --build

logs:
	$(COMPOSE) logs -f --tail=200

status:
	$(COMPOSE) ps

shell:
	$(COMPOSE) exec $(APP) bash

python:
	$(COMPOSE) exec $(APP) python

test:
	$(COMPOSE) exec $(APP) python -m pytest -q

cov:
	$(COMPOSE) exec $(APP) python -m pytest -q --cov=. --cov-report=term-missing

dbsh:
	$(COMPOSE) exec $(DB) psql -U dev -d sql_course

reset-db:
	$(COMPOSE) down -v
	$(COMPOSE) up -d --build

tree:
	@tree -a --prune -I "*~|__pycache__|*.bak*|.git|*_cache"
