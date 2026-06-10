.PHONY: help install backend frontend dev build screenshots up down clean

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN{FS=":.*?## "}{printf "  \033[36m%-12s\033[0m %s\n", $$1, $$2}'

install: ## Install backend (venv) and frontend (npm) dependencies
	cd backend && python3 -m venv .venv && .venv/bin/pip install -U pip -r requirements.txt
	cd frontend && npm install

backend: ## Run the FastAPI backend on :8000 (SQLite by default)
	cd backend && .venv/bin/uvicorn app.main:app --reload --port 8000

frontend: ## Run the Next.js dev server on :3000
	cd frontend && npm run dev

build: ## Production build of the frontend
	cd frontend && npm run build

screenshots: ## Capture UI screenshots with Playwright (servers must be running)
	cd scripts && npm install && npx playwright install chromium && node screenshot.mjs

up: ## Start the full stack (Postgres + backend + frontend) via Docker
	docker compose up --build

down: ## Stop the Docker stack
	docker compose down

clean: ## Remove the local SQLite database
	rm -f backend/ota.db
