import json
import socket
import threading
from pathlib import Path

import pytest

from internal.ipc import IPCClient


def test_enter_connects_to_unix_socket(tmp_path: Path) -> None:
    socket_path = tmp_path / "ipc.sock"
    server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    server.bind(str(socket_path))
    server.listen(1)

    try:
        with IPCClient(socket_path=socket_path) as client:
            assert client._socket is not None
            connection, _ = server.accept()
            connection.close()

        assert client._socket is None
    finally:
        server.close()


def test_exit_closes_socket(tmp_path: Path) -> None:
    socket_path = tmp_path / "ipc.sock"
    server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    server.bind(str(socket_path))
    server.listen(1)

    try:
        client = IPCClient(socket_path=socket_path)

        with client:
            connection, _ = server.accept()

        assert client._socket is None
        connection.close()
    finally:
        server.close()


def test_send_sends_request_and_receives_response(
    tmp_path: Path,
) -> None:
    socket_path = tmp_path / "ipc.sock"
    request = {"type": "RUN_TASK", "root": "/project", "args": {"task_id": "001"}}
    response = {"status": "SUCCESS", "result": {"task_id": "001"}}

    server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    server.bind(str(socket_path))
    server.listen(1)

    def handle_request() -> None:
        connection, _ = server.accept()

        with connection:
            received = b""

            while not received.endswith(b"\n"):
                received += connection.recv(65536)

            assert json.loads(received) == request
            connection.sendall(json.dumps(response).encode() + b"\n")

    thread = threading.Thread(target=handle_request)
    thread.start()

    try:
        with IPCClient(socket_path=socket_path) as client:
            result = client.send(request)

        assert result == response
    finally:
        thread.join()
        server.close()


def test_send_receives_response_in_multiple_chunks(
    tmp_path: Path,
) -> None:
    socket_path = tmp_path / "ipc.sock"
    request = {"type": "RUN_TASK"}
    response = {"status": "SUCCESS", "message": "Task completed"}

    server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    server.bind(str(socket_path))
    server.listen(1)

    def handle_request() -> None:
        connection, _ = server.accept()

        with connection:
            received = b""

            while not received.endswith(b"\n"):
                received += connection.recv(65536)

            encoded_response = json.dumps(response).encode() + b"\n"
            split_at = len(encoded_response) // 2

            connection.sendall(encoded_response[:split_at])
            connection.sendall(encoded_response[split_at:])

    thread = threading.Thread(target=handle_request)
    thread.start()

    try:
        with IPCClient(socket_path=socket_path) as client:
            result = client.send(request)

        assert result == response
    finally:
        thread.join()
        server.close()


def test_send_returns_response_when_connection_closes_without_newline(
    tmp_path: Path,
) -> None:
    socket_path = tmp_path / "ipc.sock"
    request = {"type": "RUN_TASK"}
    response = {"status": "SUCCESS"}

    server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    server.bind(str(socket_path))
    server.listen(1)

    def handle_request() -> None:
        connection, _ = server.accept()

        with connection:
            received = b""

            while not received.endswith(b"\n"):
                received += connection.recv(65536)

            connection.sendall(json.dumps(response).encode())

    thread = threading.Thread(target=handle_request)
    thread.start()

    try:
        with IPCClient(socket_path=socket_path) as client:
            result = client.send(request)

        assert result == response
    finally:
        thread.join()
        server.close()


def test_send_raises_json_decode_error_when_connection_closes_with_invalid_json(
    tmp_path: Path,
) -> None:
    socket_path = tmp_path / "ipc.sock"
    request = {"type": "RUN_TASK"}

    server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    server.bind(str(socket_path))
    server.listen(1)

    def handle_request() -> None:
        connection, _ = server.accept()

        with connection:
            received = b""

            while not received.endswith(b"\n"):
                received += connection.recv(65536)

            connection.sendall(b'{"status":')

    thread = threading.Thread(target=handle_request)
    thread.start()

    try:
        with IPCClient(socket_path=socket_path) as client:
            with pytest.raises(json.JSONDecodeError):
                client.send(request)
    finally:
        thread.join()
        server.close()


def test_enter_raises_file_not_found_error_for_missing_socket(
    tmp_path: Path,
) -> None:
    client = IPCClient(socket_path=tmp_path / "missing.sock")

    with pytest.raises(FileNotFoundError):
        client.__enter__()


def test_exit_does_nothing_when_socket_is_not_initialized(
    tmp_path: Path,
) -> None:
    client = IPCClient(socket_path=tmp_path / "ipc.sock")

    client.__exit__(None, None, None)

    assert client._socket is None
