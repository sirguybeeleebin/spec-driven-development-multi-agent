#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$SCRIPT_DIR"
SHOP_DIR="$REPO_ROOT/benchmarks/shop"
SOCKET_PATH="$REPO_ROOT/.sddma.sock"
TASK_ID="001_products_repository"

CLI=(
    uv run --project "$REPO_ROOT"
    python -c
    'from internal.apps.cli import parse_cli_args; args = parse_cli_args(); args.func(args)'
)

[[ -f "$REPO_ROOT/internal/apps/cli.py" ]] || {
    echo "CLI entry point not found: $REPO_ROOT/internal/apps/cli.py" >&2
    exit 1
}

[[ -d "$SHOP_DIR" ]] || {
    echo "Shop benchmark directory not found: $SHOP_DIR" >&2
    exit 1
}

cd "$SHOP_DIR"

echo "==> workspace: $SHOP_DIR"
echo

echo "==> step 1/3: info"
PYTHONPATH="$REPO_ROOT${PYTHONPATH:+:$PYTHONPATH}" \
    "${CLI[@]}" \
    --root "$SHOP_DIR" \
    --socket-path "$SOCKET_PATH" \
    info

echo
echo "==> step 2/3: init"
PYTHONPATH="$REPO_ROOT${PYTHONPATH:+:$PYTHONPATH}" \
    "${CLI[@]}" \
    --root "$SHOP_DIR" \
    --socket-path "$SOCKET_PATH" \
    init

echo
echo "==> step 3/3: run task $TASK_ID"
PYTHONPATH="$REPO_ROOT${PYTHONPATH:+:$PYTHONPATH}" \
    exec "${CLI[@]}" \
    --root "$SHOP_DIR" \
    --socket-path "$SOCKET_PATH" \
    run task "$TASK_ID"