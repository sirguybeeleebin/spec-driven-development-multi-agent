.PHONY: test format build-ext

test:
	uv run pytest -s -vv --ignore=benchmarks --tb=long

format:
	uv run ruff check . --exclude benchmarks --fix
	uv run ruff format . --exclude benchmarks

build-ext:
	cd cmd/vscode-ext && npm install && npm run clean:all && npm run check-types && npm run compile && npm test