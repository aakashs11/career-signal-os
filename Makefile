SHELL := /bin/bash

PYTHON ?= python3
BACKEND_DIR := apps/api
FRONTEND_DIR := apps/web
COUNCIL_DIR := vendor/llmcouncil

.PHONY: help db-up db-down backend-install backend-dev backend-migrate frontend-install frontend-dev council-install council-dev dev bootstrap test lint fmt

help:
	@echo "Available targets:"
	@echo "  make bootstrap         - Install backend + frontend dependencies"
	@echo "  make db-up             - Start local Postgres"
	@echo "  make db-down           - Stop local Postgres"
	@echo "  make backend-install   - Install backend package in .venv"
	@echo "  make backend-migrate   - Apply database migrations"
	@echo "  make backend-dev       - Run FastAPI dev server"
	@echo "  make frontend-install  - Install frontend dependencies"
	@echo "  make frontend-dev      - Run Next.js dev server"
	@echo "  make council-install   - Install and build the council bridge dependency"
	@echo "  make council-dev       - Run the local council bridge"
	@echo "  make dev               - Run backend + frontend (council is optional)"
	@echo "  make test              - Run backend tests"
	@echo "  make lint              - Run backend + frontend linters"
	@echo "  make fmt               - Format backend + frontend code"

bootstrap: backend-install frontend-install

db-up:
	docker compose up -d postgres

db-down:
	docker compose down

backend-install:
	cd $(BACKEND_DIR) && $(PYTHON) -m venv .venv
	cd $(BACKEND_DIR) && . .venv/bin/activate && pip install --upgrade pip && pip install -e ".[dev]"

backend-migrate:
	cd $(BACKEND_DIR) && . .venv/bin/activate && alembic upgrade head

backend-dev:
	cd $(BACKEND_DIR) && . .venv/bin/activate && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

frontend-install:
	cd $(FRONTEND_DIR) && npm install

frontend-dev:
	cd $(FRONTEND_DIR) && npm run dev

council-install:
	cd $(COUNCIL_DIR) && npm install && npm run build

council-dev:
	node apps/council-bridge/server.mjs

dev:
	@echo "Run 'make council-dev', 'make backend-dev', and 'make frontend-dev' in separate terminals."

test:
	cd $(BACKEND_DIR) && . .venv/bin/activate && pytest -q

lint:
	cd $(BACKEND_DIR) && . .venv/bin/activate && ruff check . && mypy app
	cd $(FRONTEND_DIR) && npm run lint

fmt:
	cd $(BACKEND_DIR) && . .venv/bin/activate && ruff format .
	cd $(FRONTEND_DIR) && npm run format
