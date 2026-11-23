test:
	uv run pytest
lint:
	uv run ruff check .
	uv run mypy src
dev:
	python play.py
simulate:
	uv run python examples/basic_simulation.py
