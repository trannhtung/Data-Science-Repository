.PHONY: setup lint format types test check smoke new

setup:  ## Install everything and activate the Git hooks
	uv sync --all-packages
	uv run pre-commit install

lint:
	uv run ruff check .
	uv run ruff format --check .

format:
	uv run ruff check --fix .
	uv run ruff format .

types:
	uv run mypy packages/*/src templates/*/src projects/*/src scripts

test:
	uv run pytest

check: lint types test  ## Same checks as in CI

smoke:  ## Run every template and project end to end
	uv run python scripts/run_all.py

new:  ## make new TEMPLATE=tabular-ml NAME=customer-churn
	uv run python scripts/new_project.py --template "$(TEMPLATE)" --name "$(NAME)"
