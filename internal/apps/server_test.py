import asyncio
import json
import signal
import sys
from pathlib import Path

import pytest

from internal.apps.server import parse_server_args


def test_parse_server_args_returns_defaults(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["server"])

    args = parse_server_args()

    assert args.socket_path == Path(".sddma.sock")
    assert args.max_pool_size == 4


def test_parse_server_args_accepts_custom_socket_path(monkeypatch):
    monkeypatch.setattr(
        sys,
        "argv",
        ["server", "--socket-path", "/tmp/custom.sock"],
    )

    args = parse_server_args()

    assert args.socket_path == Path("/tmp/custom.sock")


def test_parse_server_args_accepts_custom_max_pool_size(monkeypatch):
    monkeypatch.setattr(
        sys,
        "argv",
        ["server", "--max-pool-size", "8"],
    )

    args = parse_server_args()

    assert args.max_pool_size == 8


def test_parse_server_args_accepts_all_options(monkeypatch):
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "server",
            "--socket-path",
            "/tmp/sddma-test.sock",
            "--max-pool-size",
            "2",
        ],
    )

    args = parse_server_args()

    assert args.socket_path == Path("/tmp/sddma-test.sock")
    assert args.max_pool_size == 2


def test_parse_server_args_rejects_invalid_max_pool_size(monkeypatch):
    monkeypatch.setattr(
        sys,
        "argv",
        ["server", "--max-pool-size", "invalid"],
    )

    with pytest.raises(SystemExit):
        parse_server_args()


async def wait_for_socket(
    socket_path: Path,
    process: asyncio.subprocess.Process,
) -> None:
    for _ in range(100):
        if socket_path.exists():
            return

        if process.returncode is not None:
            raise RuntimeError(f"Server exited with code {process.returncode}")

        await asyncio.sleep(0.05)

    raise TimeoutError("Server socket was not created")


async def read_response(
    reader: asyncio.StreamReader,
) -> list[dict]:
    messages = []

    while True:
        line = await asyncio.wait_for(reader.readline(), timeout=5)

        if not line:
            break

        message = json.loads(line)
        messages.append(message)

        if message.get("status") == "completed":
            break

    return messages


def test_server_handles_healthcheck_request(tmp_path: Path):
    socket_path = tmp_path / "server.sock"

    script = (
        "import asyncio, sys\n"
        "from pathlib import Path\n"
        "from internal.apps.server import run_server\n"
        "asyncio.run(run_server(Path(sys.argv[1]), 1))\n"
    )

    async def run_test() -> None:
        process = await asyncio.create_subprocess_exec(
            sys.executable,
            "-c",
            script,
            str(socket_path),
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL,
        )

        writer = None

        try:
            await wait_for_socket(socket_path, process)

            reader, writer = await asyncio.wait_for(
                asyncio.open_unix_connection(str(socket_path)),
                timeout=5,
            )

            request = {
                "request_id": "healthcheck-test",
                "actor": "system",
                "action": "check",
                "args": {},
            }

            writer.write(json.dumps(request).encode() + b"\n")
            await writer.drain()

            messages = await read_response(reader)

            assert messages == [
                {
                    "type": "response",
                    "request_id": "healthcheck-test",
                    "status": "accepted",
                },
                {
                    "type": "response",
                    "request_id": "healthcheck-test",
                    "status": "completed",
                    "data": {"status": "ok"},
                },
            ]

        finally:
            if writer is not None:
                writer.close()
                await writer.wait_closed()

            if process.returncode is None:
                process.send_signal(signal.SIGTERM)

            await asyncio.wait_for(process.wait(), timeout=5)

    asyncio.run(run_test())
