#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$SCRIPT_DIR"
SHOP_DIR="$REPO_ROOT/benchmarks/shop"
SOCKET_PATH="$SCRIPT_DIR/.sddma.command.sock"
TASK_ID="001_products_repository"

cd "$SHOP_DIR"

export PYTHONPATH="$REPO_ROOT${PYTHONPATH:+:$PYTHONPATH}"

SERVER=(
    uv run --project "$REPO_ROOT"
    python -m cmd.server
    --socket-path "$SOCKET_PATH"
    --max-pool-size 4
)

CLI=(
    uv run --project "$REPO_ROOT"
    python -m cmd.cli
)

echo "==> start server"
"${SERVER[@]}" &
SERVER_PID=$!

cleanup() {
    kill "$SERVER_PID" 2>/dev/null || true
    wait "$SERVER_PID" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

echo "==> wait for server socket"

for _ in {1..100}; do
    if [[ -S "$SOCKET_PATH" ]]; then
        break
    fi

    if ! kill -0 "$SERVER_PID" 2>/dev/null; then
        echo "Server exited before creating socket"
        exit 1
    fi

    sleep 0.1
done

if [[ ! -S "$SOCKET_PATH" ]]; then
    echo "Server socket was not created: $SOCKET_PATH"
    exit 1
fi

echo
echo "==> info"
"${CLI[@]}" --root "$SHOP_DIR" info

echo
echo "==> init"
"${CLI[@]}" --root "$SHOP_DIR" init

echo
echo "==> task run $TASK_ID"
"${CLI[@]}" \
    --root "$SHOP_DIR" \
    --socket-path "$SOCKET_PATH" \
    task run "$TASK_ID"