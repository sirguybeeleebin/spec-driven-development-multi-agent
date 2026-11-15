import json
import socket
from collections.abc import Iterator
from concurrent.futures import Future, ThreadPoolExecutor
from pathlib import Path
from unittest.mock import Mock

import pytest

from internal.ipc import IPCServer


@pytest.fixture
def server_components(
    tmp_path: Path,
) -> Iterator[tuple[IPCServer, Mock, Path, ThreadPoolExecutor]]:
    socket_path = tmp_path / "ipc.sock"

    server_socket = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    server_socket.bind(str(socket_path))
    server_socket.listen(5)

    router = Mock()
    executor = ThreadPoolExecutor(max_workers=4)

    server = IPCServer(
        socket=server_socket,
        router=router,
        executor=executor,
    )

    try:
        yield server, router, socket_path, executor
    finally:
        server_socket.close()
        executor.shutdown(wait=True)
        socket_path.unlink(missing_ok=True)


@pytest.fixture
def server_thread_executor() -> Iterator[ThreadPoolExecutor]:
    executor = ThreadPoolExecutor(max_workers=1)

    try:
        yield executor
    finally:
        executor.shutdown(wait=True)


def start_server(
    server: IPCServer,
    server_thread_executor: ThreadPoolExecutor,
) -> Future:
    return server_thread_executor.submit(server.serve_forever)


def stop_server(
    server: IPCServer,
    server_future: Future,
) -> None:
    try:
        server._socket.shutdown(socket.SHUT_RDWR)
    except OSError:
        pass
    finally:
        server._socket.close()

    with pytest.raises(OSError):
        server_future.result(timeout=5)


def send_request(socket_path: Path, request: dict) -> dict | None:
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
        client.settimeout(5)
        client.connect(str(socket_path))
        client.sendall((json.dumps(request) + "\n").encode())

        response = b""

        while True:
            chunk = client.recv(4096)

            if not chunk:
                break

            response += chunk

    if not response:
        return None

    return json.loads(response.split(b"\n", maxsplit=1)[0])


def test_serve_forever_handles_request_and_returns_response(
    server_components: tuple[IPCServer, Mock, Path, ThreadPoolExecutor],
    server_thread_executor: ThreadPoolExecutor,
) -> None:
    server, router, socket_path, _ = server_components

    request = {
        "command": "RUN_TASK",
        "root": "/project",
        "args": {"task_id": "001"},
    }
    response = {"status": "SUCCESS", "result": {"task_id": "001"}}
    router.route.return_value = response

    server_future = start_server(server, server_thread_executor)

    try:
        result = send_request(socket_path, request)

        assert result == response
        router.route.assert_called_once_with(request)
    finally:
        stop_server(server, server_future)


def test_serve_forever_closes_connection_when_client_sends_no_request(
    server_components: tuple[IPCServer, Mock, Path, ThreadPoolExecutor],
    server_thread_executor: ThreadPoolExecutor,
) -> None:
    server, router, socket_path, _ = server_components

    server_future = start_server(server, server_thread_executor)

    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
            client.settimeout(5)
            client.connect(str(socket_path))
            client.shutdown(socket.SHUT_WR)

            assert client.recv(4096) == b""

        router.route.assert_not_called()
    finally:
        stop_server(server, server_future)


def test_serve_forever_handles_multiple_connections(
    server_components: tuple[IPCServer, Mock, Path, ThreadPoolExecutor],
    server_thread_executor: ThreadPoolExecutor,
) -> None:
    server, router, socket_path, _ = server_components

    expected_responses = [
        {"status": "SUCCESS"},
        {"status": "ERROR"},
    ]
    router.route.side_effect = expected_responses.copy()

    requests = [
        {"command": "RUN_TASK"},
        {"command": "RUN_WORKFLOW"},
    ]

    server_future = start_server(server, server_thread_executor)

    try:
        for request, expected_response in zip(
            requests,
            expected_responses,
            strict=True,
        ):
            response = send_request(socket_path, request)

            assert response == expected_response

        assert router.route.call_count == 2
        router.route.assert_any_call(requests[0])
        router.route.assert_any_call(requests[1])
    finally:
        stop_server(server, server_future)


def test_serve_forever_returns_error_when_router_raises(
    server_components: tuple[IPCServer, Mock, Path, ThreadPoolExecutor],
    server_thread_executor: ThreadPoolExecutor,
) -> None:
    server, router, socket_path, _ = server_components
    router.route.side_effect = ValueError("Invalid command")

    request = {"command": "UNKNOWN"}

    server_future = start_server(server, server_thread_executor)

    try:
        response = send_request(socket_path, request)

        assert response == {
            "error": "Invalid command",
            "type": "ValueError",
        }

    finally:
        stop_server(server, server_future)
