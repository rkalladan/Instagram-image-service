.PHONY: help install test test-unit test-integration test-coverage start stop deploy clean

help: ## Show this help message
	@echo "Instagram Image Service - Available Commands"
	@echo "============================================="
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

install: ## Install Python dependencies
	pip install -r requirements.txt

test: ## Run all tests
	pytest tests/ -v

test-unit: ## Run unit tests only
	pytest tests/unit/ -v

test-integration: ## Run integration tests only
	pytest tests/integration/ -v

test-coverage: ## Run tests with coverage report
	pytest tests/ --cov=src --cov-report=html --cov-report=term-missing

start: ## Start LocalStack
	docker compose up -d
	@echo "Waiting for LocalStack to be ready..."
	@sleep 10
	@echo "LocalStack is ready!"

stop: ## Stop LocalStack
	docker compose down

deploy: ## Deploy services to LocalStack
	python deploy/deploy.py

clean: ## Clean up local data
	docker compose down -v
	rm -rf localstack-data/
	rm -rf deploy/*.zip
	rm -rf htmlcov/
	rm -rf .pytest_cache/
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete

dev-setup: install start deploy ## Complete development setup
	@echo "Development environment is ready!"
	@echo "API will be available at: http://localhost:4566/restapis/{api-id}/dev/_user_request_/"

test-service: ## Run the simple service test
	python test_service.py

example: ## Run the usage example
	python examples/usage_example.py

lint: ## Run code linting
	@echo "Running flake8..."
	@if command -v flake8 >/dev/null 2>&1; then \
		flake8 src/ tests/ --max-line-length=100 --ignore=E203,W503; \
	else \
		echo "flake8 not installed. Install with: pip install flake8"; \
	fi

format: ## Format code with black
	@echo "Running black..."
	@if command -v black >/dev/null 2>&1; then \
		black src/ tests/ examples/ --line-length=100; \
	else \
		echo "black not installed. Install with: pip install black"; \
	fi

check: lint test ## Run linting and tests

all: clean install dev-setup test ## Complete setup and test
