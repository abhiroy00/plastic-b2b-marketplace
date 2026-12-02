# Developer shortcuts. Requires GNU make; every target is a thin wrapper over documented commands.
PY      := backend/.venv/bin/python
PYWIN   := backend/.venv/Scripts/python.exe
PYTHON  := $(if $(wildcard $(PYWIN)),$(PYWIN),$(PY))

.PHONY: help up up-full up-monitoring down backend-setup frontend-setup migrate seed run-backend run-worker run-frontend \
        test test-backend test-frontend test-e2e lint format security build clean-docker

help:
	@grep -E '^[a-z-]+:.*?##' $(MAKEFILE_LIST) | awk -F':.*?## ' '{printf "  %-18s %s\n", $$1, $$2}'

up:               ## Start Postgres, Redis and Mailpit (127.0.0.1 only)
	docker compose up -d postgres redis mailpit
up-full:          ## Start everything in containers (backend, worker, beat)
	docker compose --profile full up -d --build
up-monitoring:    ## Add Prometheus + Grafana (optional profile)
	docker compose --profile monitoring up -d
down:             ## Stop the local stack
	docker compose --profile full --profile monitoring down

backend-setup:    ## Create venv (Python 3.13) and install locked dependencies
	cd backend && uv venv --python 3.13 .venv && uv pip install --python .venv/bin/python --require-hashes -r requirements/dev.txt
frontend-setup:   ## Install frontend dependencies from the lock file
	cd frontend && npm ci

migrate:          ## Apply database migrations
	cd backend && ../$(PYTHON) manage.py migrate
seed:             ## Create synthetic DEV users (prints the password once)
	cd backend && ../$(PYTHON) manage.py seed_dev_users
run-backend:      ## Django dev server on :8000
	cd backend && ../$(PYTHON) manage.py runserver
run-worker:       ## Celery worker (use -P solo on Windows)
	cd backend && ../$(PYTHON) -m celery -A config worker -l info -P solo
run-frontend:     ## Vite dev server on :5173 (proxies /api to :8000)
	cd frontend && npm run dev

test: test-backend test-frontend  ## Backend + frontend unit/integration tests
test-backend:
	cd backend && ../$(PYTHON) -m pytest --cov
test-frontend:
	cd frontend && npm run test:coverage
test-e2e:         ## Playwright smoke tests
	cd frontend && npm run test:e2e

lint:             ## All linters / type checks
	cd backend && ../$(PYTHON) -m ruff check . && ../$(PYTHON) -m ruff format --check .
	cd frontend && npm run lint && npm run format:check && npm run typecheck
format:
	cd backend && ../$(PYTHON) -m ruff format . && ../$(PYTHON) -m ruff check --fix .
	cd frontend && npm run format
security:         ## Bandit + pip-audit + npm audit
	cd backend && ../$(PYTHON) -m bandit -q -c pyproject.toml -r apps config && ../$(PYTHON) -m pip_audit -r requirements/base.txt --require-hashes --disable-pip
	cd frontend && npm audit --omit=dev --audit-level=high
build:            ## Production frontend build + container images
	cd frontend && npm run build
	docker build -t plastic-backend:local backend
	docker build -f frontend/Dockerfile -t plastic-edge:local .
