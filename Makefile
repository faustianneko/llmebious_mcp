# Makefile for nmebious MCP server

.PHONY: help install test run clean dev-install

help:  ## Show this help message
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

install:  ## Install dependencies using uv
	uv sync

dev-install:  ## Install with dev dependencies
	uv sync --extra test --dev

test:  ## Run tests
	uv run python test_mcp.py

run:  ## Run the MCP server
	uv run python mcp_server.py

clean:  ## Clean up generated files
	rm -rf .venv/
	rm -f uv.lock
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -name "*.pyc" -delete

check:  ## Check if uv is installed
	@command -v uv >/dev/null 2>&1 || { echo >&2 "uv is not installed. Please install it first: curl -LsSf https://astral.sh/uv/install.sh | sh"; exit 1; }

setup: check install  ## Full setup: check uv installation and install dependencies

# Environment setup
setup-env:  ## Create .env file from example
	@if [ ! -f .env ]; then \
		cp .env.example .env; \
		echo "Created .env from .env.example - please configure it"; \
	else \
		echo ".env already exists"; \
	fi

# Docker-related (if you want to containerize the MCP server)
docker-build:  ## Build Docker image for MCP server
	docker build -t nmebious-mcp-server .

docker-run:  ## Run MCP server in Docker
	docker run --env-file .env -it nmebious-mcp-server