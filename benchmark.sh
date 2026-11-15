#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$SCRIPT_DIR"
SHOP_DIR="$REPO_ROOT/benchmarks/shop"
SOCKET_PATH="$SCRIPT_DIR/.sddma.command.sock"
TASK_ID="001_products_repository"

cd "$SHOP_DIR"

export PYTHONPATH="$REPO_ROOT${PYTHONPATH:+:$PYTHONPATH}"

CLI=(
    uv run --project "$REPO_ROOT"
    python "$REPO_ROOT/cmd/cli/main.py"
)

echo "==> info"
"${CLI[@]}" --root "$SHOP_DIR" info

echo
echo "==> init"
"${CLI[@]}" --root "$SHOP_DIR" init

echo
echo "==> run task $TASK_ID"
"${CLI[@]}" --root "$SHOP_DIR" \
    run task "$TASK_ID" \
    --command-socket-path "$SOCKET_PATH"
