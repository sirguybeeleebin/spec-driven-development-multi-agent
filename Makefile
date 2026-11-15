.PHONY: test format

test:
	uv run pytest -s

format:
	uv run autoflake --recursive --in-place --remove-all-unused-imports --remove-unused-variables --exclude benchmarks .
	uv run ruff check . --exclude benchmarks --fix
	uv run ruff format . --exclude benchmarks
