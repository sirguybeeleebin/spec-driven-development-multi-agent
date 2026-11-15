import signal
import socket
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import Mock, call, patch

import pytest

from internal.apps.server import parse_server_args, run_server


def test_parse_server_args_uses_defaults():
    with patch("sys.argv", ["sddma-server"]):
        args = parse_server_args()

    assert args.socket_path == Path.cwd() / ".sddma.sock"
    assert args.max_workers == 4


def test_parse_server_args_uses_provided_values(tmp_path):
    socket_path = tmp_path / "server.sock"

    with patch(
        "sys.argv",
        [
            "sddma-server",
            "--socket-path",
            str(socket_path),
            "--max-workers",
            "8",
        ],
    ):
        args = parse_server_args()

    assert args.socket_path == socket_path
    assert args.max_workers == 8


@patch("internal.apps.server.signal.signal")
@patch("internal.apps.server.IPCServer")
@patch("internal.apps.server.socket.socket")
def test_run_server(
    socket_mock,
    ipc_server_class,
    signal_mock,
    tmp_path,
):
    socket_path = tmp_path / "nested" / "server.sock"
    previous_handler = Mock()

    signal_mock.return_value = previous_handler

    run_server(socket_path=socket_path)

    socket_mock.assert_called_once_with(
        socket.AF_UNIX,
        socket.SOCK_STREAM,
    )
    server_socket = socket_mock.return_value

    server_socket.bind.assert_called_once_with(str(socket_path))
    server_socket.listen.assert_called_once_with()

    ipc_server_class.assert_called_once()
    kwargs = ipc_server_class.call_args.kwargs

    assert kwargs["socket"] is server_socket
    assert kwargs["router"] is not None
    assert isinstance(kwargs["executor"], ThreadPoolExecutor)

    ipc_server_class.return_value.serve_forever.assert_called_once_with()

    assert signal_mock.call_args_list[0][0][0] == signal.SIGINT
    assert signal_mock.call_args_list[1][0][0] == signal.SIGTERM

    handler = signal_mock.call_args_list[0][0][1]
    assert callable(handler)
    assert signal_mock.call_args_list[1][0][1] is handler

    assert signal_mock.call_args_list[2:] == [
        call(signal.SIGINT, previous_handler),
        call(signal.SIGTERM, previous_handler),
    ]

    server_socket.close.assert_called_once_with()
    assert not socket_path.exists()


@patch("internal.apps.server.signal.signal")
@patch("internal.apps.server.IPCServer")
@patch("internal.apps.server.socket.socket")
def test_run_server_uses_provided_max_workers(
    socket_mock,
    ipc_server_class,
    signal_mock,
    tmp_path,
):
    run_server(
        socket_path=tmp_path / "server.sock",
        max_workers=8,
    )

    executor = ipc_server_class.call_args.kwargs["executor"]

    assert executor._max_workers == 8


@patch("internal.apps.server.signal.signal")
@patch("internal.apps.server.IPCServer")
@patch("internal.apps.server.socket.socket")
def test_run_server_removes_existing_socket_path(
    socket_mock,
    ipc_server_class,
    signal_mock,
    tmp_path,
):
    socket_path = tmp_path / "server.sock"
    socket_path.touch()

    run_server(socket_path=socket_path)

    assert not socket_path.exists()


@patch("internal.apps.server.signal.signal")
@patch("internal.apps.server.IPCServer")
@patch("internal.apps.server.socket.socket")
def test_run_server_propagates_unexpected_socket_error(
    socket_mock,
    ipc_server_class,
    signal_mock,
    tmp_path,
):
    ipc_server_class.return_value.serve_forever.side_effect = OSError(
        "Server failed",
    )

    with pytest.raises(OSError, match="Server failed"):
        run_server(socket_path=tmp_path / "server.sock")

    socket_mock.return_value.close.assert_called_once_with()


@patch("internal.apps.server.signal.signal")
@patch("internal.apps.server.IPCServer")
@patch("internal.apps.server.socket.socket")
def test_run_server_suppresses_socket_error_after_signal(
    socket_mock,
    ipc_server_class,
    signal_mock,
    tmp_path,
):
    handlers = {}

    def register_signal(sig, handler):
        handlers[sig] = handler
        return Mock()

    signal_mock.side_effect = register_signal

    server_socket = socket_mock.return_value

    def stop_server():
        handlers[signal.SIGTERM](signal.SIGTERM, None)
        raise OSError("Socket closed")

    ipc_server_class.return_value.serve_forever.side_effect = stop_server
    server_socket.shutdown.side_effect = OSError("Socket already closed")

    run_server(socket_path=tmp_path / "server.sock")

    server_socket.shutdown.assert_called_once_with(socket.SHUT_RDWR)
    server_socket.close.assert_called_once_with()
