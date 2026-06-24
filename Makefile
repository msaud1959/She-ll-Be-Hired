# She'll Be Hired — developer task runner
# Usage: `make <target>`. Run `make help` to list targets.

COMPOSE := docker compose -f infra/docker-compose.yml --env-file .env

.DEFAULT_GOAL := help

.PHONY: help
help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-18s\033[0m %s\n", $$1, $$2}'

.PHONY: up
up: ## Build and start the full local stack (db, redis, minio, api, worker, renderer)
	$(COMPOSE) up --build

.PHONY: up-d
up-d: ## Start the stack in the background
	$(COMPOSE) up --build -d

.PHONY: down
down: ## Stop the stack
	$(COMPOSE) down

.PHONY: logs
logs: ## Tail logs from all services
	$(COMPOSE) logs -f

.PHONY: migrate
migrate: ## Apply database migrations
	$(COMPOSE) exec api alembic upgrade head

.PHONY: makemigration
makemigration: ## Autogenerate a migration: make makemigration m="message"
	$(COMPOSE) exec api alembic revision --autogenerate -m "$(m)"

.PHONY: seed
seed: ## Seed LaTeX templates and reference data
	$(COMPOSE) exec api python -m app.scripts.seed

.PHONY: test
test: ## Run the backend test suite
	$(COMPOSE) exec api pytest -q

.PHONY: lint
lint: ## Lint + type-check the backend
	$(COMPOSE) exec api ruff check app && $(COMPOSE) exec api mypy app

.PHONY: fmt
fmt: ## Auto-format the backend
	$(COMPOSE) exec api ruff format app

.PHONY: shell
shell: ## Open a shell in the api container
	$(COMPOSE) exec api bash

.PHONY: psql
psql: ## Open a psql session against the dev database
	$(COMPOSE) exec db psql -U $${POSTGRES_USER:-shbh} -d $${POSTGRES_DB:-shellbehired}
