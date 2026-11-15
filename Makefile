.PHONY: test format run build

test:
	uv run pytest -sv --ignore=benchmarks

format:
	uv run ruff check . --exclude benchmarks --fix
	uv run ruff format . --exclude benchmarks

build:
	cd cmd/vscode-ext && rm -rf out test-out && npm ci && npm run typecheck && npm run build