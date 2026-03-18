.PHONY: up migrate run-once test logs down help

# Default target
help:
	@echo "Available commands:"
	@echo "  up        - Start all services with docker compose up -d"
	@echo "  migrate   - Run database migrations with alembic upgrade head"
	@echo "  run-once  - Run the pipeline once with python -m pipeline.run_once"
	@echo "  test      - Run tests with pytest tests/ -v"
	@echo "  logs      - Show pipeline logs with docker compose logs -f pipeline"
	@echo "  down      - Stop all services with docker compose down"
	@echo "  help      - Show this help message"

# Start all services in detached mode
up:
	docker compose up -d

# Run database migrations
migrate:
	docker compose exec api alembic upgrade head

# Run the pipeline once
run-once:
	docker compose exec pipeline python -m pipeline.run_once

# Run all tests
test:
	docker compose exec api pytest tests/ -v

# Show pipeline logs
logs:
	docker compose logs -f pipeline

# Stop all services
down:
	docker compose down

# Initialize the project (useful for first-time setup)
init: up migrate
	@echo "Waiting for services to be ready..."
	sleep 10
	@echo "Running initial pipeline execution..."
	$(MAKE) run-once
	@echo "Setup complete! Access the dashboard at http://localhost:3000"

# Development targets
dev-test:
	pytest tests/ -v

dev-run-once:
	python -m pipeline.run_once

dev-api:
	cd api && uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Database management
db-revision:
	docker compose exec api alembic revision --autogenerate -m "$(MSG)"

db-downgrade:
	docker compose exec api alembic downgrade -1

# Clean up
clean:
	docker compose down -v
	docker system prune -f
