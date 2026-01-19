COMPOSE ?= docker compose

DEV_PROFILE ?= dev
TEST_PROFILE ?= ephemeral

DEV ?= dev
DEV_DB ?= dev-db
TEST ?= test-runner
TEST_DB ?= test-db

TEST_ARGS ?=

.PHONY: help build dev-up dev-down dev-restart dev-logs dev-status dev-shell dev-python \
        test test-cov test-up test-down test-logs dbsh reset-dev-db tree

help:
	@echo ""
	@echo "targets:"
	@echo "  make dev-up        Start dev profile (db + dev container)"
	@echo "  make dev-down      Stop dev profile"
	@echo "  make dev-shell     Shell into dev container"
	@echo "  make dev-python    Run python in dev container"
	@echo "  make dbsh          Open psql to dev-db"
	@echo "  make reset-dev-db  Wipe dev-db volume and restart dev profile"
	@echo "  make test          Run tests in ephemeral profile (fresh db)"
	@echo "  make test-cov      Run tests with coverage in ephemeral profile"
	@echo "  make tree          Show project structure"
	@echo ""

build:
	$(COMPOSE) build

dev-up:
	$(COMPOSE) --profile $(DEV_PROFILE) up -d --build

dev-down:
	$(COMPOSE) --profile $(DEV_PROFILE) down

dev-restart:
	$(COMPOSE) --profile $(DEV_PROFILE) down
	$(COMPOSE) --profile $(DEV_PROFILE) up -d --build

dev-logs:
	$(COMPOSE) --profile $(DEV_PROFILE) logs -f --tail=200

dev-status:
	$(COMPOSE) --profile $(DEV_PROFILE) ps

dev-shell:
	$(COMPOSE) --profile $(DEV_PROFILE) exec $(DEV) bash

dev-python:
	$(COMPOSE) --profile $(DEV_PROFILE) exec $(DEV) python

dbsh:
	$(COMPOSE) --profile $(DEV_PROFILE) exec $(DEV_DB) psql -U dev -d sql_artifacts_dev_db

reset-dev-db:
	$(COMPOSE) --profile $(DEV_PROFILE) down -v
	$(COMPOSE) --profile $(DEV_PROFILE) up -d --build

# Ephemeral test run: start test-db, run test-runner once, remove test-runner container after exit.
test:
	$(COMPOSE) --profile $(TEST_PROFILE) run --rm $(TEST) python -m pytest $(TEST_ARGS)

test-cov:
	$(COMPOSE) --profile $(TEST_PROFILE) run --rm $(TEST) \
		python -m pytest --cov=src --cov-report=term-missing $(TEST_ARGS)

# Optional: keep ephemeral services running for debugging
test-up:
	$(COMPOSE) --profile $(TEST_PROFILE) up -d --build

test-down:
	$(COMPOSE) --profile $(TEST_PROFILE) down -v

test-logs:
	$(COMPOSE) --profile $(TEST_PROFILE) logs -f --tail=200

tree:
	@tree -a --prune -I "*~|__pycache__|*.bak*|.git|*_cache"
