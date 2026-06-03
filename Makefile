.PHONY: build up down logs test migrate seed clean deploy

# Start the entire stack in detached mode
up:
	docker-compose up -d --build

# Stop the stack
down:
	docker-compose down

# View logs for all services
logs:
	docker-compose logs -f

# Run backend tests
test-backend:
	docker-compose exec backend pytest tests/ -v

# Run frontend tests
test-frontend:
	docker-compose exec frontend npm run test

# Run database migrations
migrate:
	docker-compose exec backend alembic upgrade head

# Clean up docker volumes and networks
clean:
	docker-compose down -v --remove-orphans
