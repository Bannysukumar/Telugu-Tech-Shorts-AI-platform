.PHONY: help up down logs ps build restart backup restore create-admin test test-backend test-frontend health

help:
	@echo "Telugu Tech Shorts AI"
	@echo "  make up             Start the full stack"
	@echo "  make down           Stop the stack"
	@echo "  make build          Build images"
	@echo "  make logs           Follow logs"
	@echo "  make ps             Show container status"
	@echo "  make create-admin   Create the first administrator"
	@echo "  make backup         Backup MongoDB and media metadata"
	@echo "  make restore        Restore the latest backup"
	@echo "  make test           Run backend and frontend tests"
	@echo "  make health         Check service health"

up:
	docker compose up -d --build

down:
	docker compose down

build:
	docker compose build

logs:
	docker compose logs -f --tail=200

ps:
	docker compose ps

restart:
	docker compose restart

create-admin:
	docker compose exec backend python -m app.cli create-admin

backup:
	bash deployment/backup/backup.sh

restore:
	bash deployment/backup/restore.sh

test-backend:
	cd backend && python -m pytest -q

test-frontend:
	cd frontend && npm test -- --run

test: test-backend test-frontend

health:
	curl -fsS http://127.0.0.1:$${FRONTEND_PORT:-8080}/api/v1/health
	@echo
	curl -fsS http://127.0.0.1:$${FRONTEND_PORT:-8080}/api/v1/ready
	@echo
