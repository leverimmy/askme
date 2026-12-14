-include config/.env

PYTHON := .venv/bin/python
COMPOSE := docker compose --env-file config/.env

.PHONY: init setup dev owner build check test e2e up down server-owner

init:
	python3 -m config.init

setup: init
	uv sync --frozen
	npm ci --ignore-scripts --no-fund --no-audit
	npm run build
	$(PYTHON) manage.py migrate

dev:
	$(PYTHON) manage.py runserver $(DEV_BIND):$(DEV_PORT)

owner:
	$(PYTHON) manage.py owner

build:
	npm run build

check:
	.venv/bin/ruff format --check .
	.venv/bin/ruff check .
	npm run lint
	$(PYTHON) manage.py makemigrations --check --dry-run
	DJANGO_ENV=production $(PYTHON) manage.py check --deploy
	$(COMPOSE) config --quiet

test: build
	$(PYTHON) manage.py test
	npm test

e2e: build
	npm run e2e

up: init
	$(COMPOSE) up -d --build

down:
	$(COMPOSE) down

server-owner:
	$(COMPOSE) exec web python manage.py owner
