.PHONY: install-web install-api dev-api dev-web test-api build-web

install-web:
	npm install

install-api:
	cd apps/api && python3 -m venv .venv && . .venv/bin/activate && pip install -U pip && pip install -e ".[dev]"

dev-api:
	cd apps/api && . .venv/bin/activate && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

dev-web:
	npm run dev:web

test-api:
	cd apps/api && . .venv/bin/activate && pytest

build-web:
	npm run build:web
