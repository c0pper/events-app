.PHONY: infra-up infra-down api-migrate api-seed api-test api-dev worker-dev mobile-check

UV := PATH="$(HOME)/.local/bin:$(PATH)" uv

infra-up:
	docker compose -f infra/docker-compose.yml up -d

infra-down:
	docker compose -f infra/docker-compose.yml down

api-migrate:
	cd services/api && $(UV) run alembic upgrade head

api-seed:
	cd services/api && $(UV) run events-seed

api-test:
	cd services/api && $(UV) run pytest -q

api-dev:
	cd services/api && $(UV) run events-api

worker-dev:
	cd services/worker && $(UV) run events-worker

mobile-check:
	cd apps/mobile && npx tsc --noEmit && npx expo lint && npm test
