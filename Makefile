.PHONY: install run test lint format docker-build docker-run

install:
	python -m venv .venv && . .venv/bin/activate && pip install -r requirements-dev.txt

run:
	uvicorn app.main:app --reload --port 8080

test:
	pytest --cov=app --cov-report=term-missing

lint:
	ruff check . && ruff format --check .

format:
	ruff check --fix . && ruff format .

docker-build:
	docker build -t taskboard:local .

docker-run: docker-build
	docker run --rm -p 8080:8080 taskboard:local
