from __future__ import annotations

import asyncio
import signal
import socket
from pathlib import Path
from unittest.mock import AsyncMock, Mock, call

import pytest

import internal.apps.server as server_module
from internal.models import Actions, Actors


class TestParseServerArgs:
    def test_returns_default_arguments(
        self,
        monkeypatch,
        tmp_path: Path,
    ):
        monkeypatch.chdir(tmp_path)
        monkeypatch.setattr("sys.argv", ["server"])

        result = server_module.parse_server_args()

        assert result.command_socket_path == (tmp_path / ".sddma.command.sock")
        assert result.max_pool_size == 4

    def test_returns_custom_arguments(
        self,
        monkeypatch,
        tmp_path: Path,
    ):
        socket_path = tmp_path / "custom.sock"

        monkeypatch.setattr(
            "sys.argv",
            [
                "server",
                "--command-socket-path",
                str(socket_path),
                "--max-pool-size",
                "8",
            ],
        )

        result = server_module.parse_server_args()

        assert result.command_socket_path == socket_path
        assert result.max_pool_size == 8

    def test_rejects_invalid_max_pool_size(
        self,
        monkeypatch,
    ):
        monkeypatch.setattr(
            "sys.argv",
            [
                "server",
                "--max-pool-size",
                "invalid",
            ],
        )

        with pytest.raises(SystemExit):
            server_module.parse_server_args()


class TestRunServer:
    @pytest.fixture
    def server_mocks(self, monkeypatch, tmp_path: Path):
        command_socket_path = tmp_path / "sockets" / "server.sock"

        loop = Mock()
        monkeypatch.setattr(
            server_module.asyncio,
            "get_running_loop",
            Mock(return_value=loop),
        )

        command_socket = Mock()
        socket_constructor = Mock(return_value=command_socket)

        monkeypatch.setattr(
            server_module.socket,
            "socket",
            socket_constructor,
        )

        router = Mock()
        router_constructor = Mock(return_value=router)

        monkeypatch.setattr(
            server_module,
            "IPCRouter",
            router_constructor,
        )

        ipc_server = Mock()
        ipc_server.run = AsyncMock()

        ipc_server_constructor = Mock(return_value=ipc_server)

        monkeypatch.setattr(
            server_module,
            "IPCServer",
            ipc_server_constructor,
        )

        factory_names = [
            "ListTasksFactory",
            "RunTaskFactory",
            "CancelTaskFactory",
            "ListWorkflowsFactory",
            "RunWorkflowFactory",
            "CancelWorkflowFactory",
            "GetStateFactory",
            "AddItemFactory",
            "MessageFactory",
            "SelectItemFactory",
            "ApproveItemFactory",
            "ApproveSectionFactory",
            "BuildFactory",
            "PreviewFactory",
            "SaveFactory",
        ]

        factories = {}

        for name in factory_names:
            factory = Mock(name=name)
            constructor = Mock(return_value=factory)

            monkeypatch.setattr(
                server_module,
                name,
                constructor,
            )

            factories[name] = {
                "instance": factory,
                "constructor": constructor,
            }

        return {
            "command_socket_path": command_socket_path,
            "loop": loop,
            "command_socket": command_socket,
            "socket_constructor": socket_constructor,
            "router": router,
            "router_constructor": router_constructor,
            "ipc_server": ipc_server,
            "ipc_server_constructor": ipc_server_constructor,
            "factories": factories,
        }

    async def test_starts_server_and_registers_factories(
        self,
        server_mocks,
    ):
        mocks = server_mocks
        command_socket_path = mocks["command_socket_path"]
        loop = mocks["loop"]
        command_socket = mocks["command_socket"]
        router = mocks["router"]
        ipc_server = mocks["ipc_server"]

        await server_module.run_server(
            command_socket_path=command_socket_path,
            max_pool_size=8,
        )

        assert command_socket_path.parent.exists()

        mocks["socket_constructor"].assert_called_once_with(
            socket.AF_UNIX,
            socket.SOCK_STREAM,
        )

        command_socket.bind.assert_called_once_with(
            str(command_socket_path),
        )
        command_socket.listen.assert_called_once_with()
        command_socket.setblocking.assert_called_once_with(False)

        loop.add_signal_handler.assert_has_calls(
            [
                call(signal.SIGINT, asyncio.Event.set),
                call(signal.SIGTERM, asyncio.Event.set),
            ],
            any_order=True,
        )

        mocks["router_constructor"].assert_called_once_with()

        expected_registrations = [
            call(
                Actors.TASK,
                Actions.LIST,
                mocks["factories"]["ListTasksFactory"]["instance"],
            ),
            call(
                Actors.TASK,
                Actions.RUN,
                mocks["factories"]["RunTaskFactory"]["instance"],
            ),
            call(
                Actors.TASK,
                Actions.CANCEL,
                mocks["factories"]["CancelTaskFactory"]["instance"],
            ),
            call(
                Actors.WORKFLOW,
                Actions.LIST,
                mocks["factories"]["ListWorkflowsFactory"]["instance"],
            ),
            call(
                Actors.WORKFLOW,
                Actions.RUN,
                mocks["factories"]["RunWorkflowFactory"]["instance"],
            ),
            call(
                Actors.WORKFLOW,
                Actions.CANCEL,
                mocks["factories"]["CancelWorkflowFactory"]["instance"],
            ),
            call(
                Actors.BUILDER,
                Actions.GET_STATE,
                mocks["factories"]["GetStateFactory"]["instance"],
            ),
            call(
                Actors.BUILDER,
                Actions.ADD_ITEM,
                mocks["factories"]["AddItemFactory"]["instance"],
            ),
            call(
                Actors.BUILDER,
                Actions.MESSAGE,
                mocks["factories"]["MessageFactory"]["instance"],
            ),
            call(
                Actors.BUILDER,
                Actions.SELECT_ITEM,
                mocks["factories"]["SelectItemFactory"]["instance"],
            ),
            call(
                Actors.BUILDER,
                Actions.APPROVE_ITEM,
                mocks["factories"]["ApproveItemFactory"]["instance"],
            ),
            call(
                Actors.BUILDER,
                Actions.APPROVE_SECTION,
                mocks["factories"]["ApproveSectionFactory"]["instance"],
            ),
            call(
                Actors.BUILDER,
                Actions.BUILD,
                mocks["factories"]["BuildFactory"]["instance"],
            ),
            call(
                Actors.BUILDER,
                Actions.PREVIEW,
                mocks["factories"]["PreviewFactory"]["instance"],
            ),
            call(
                Actors.BUILDER,
                Actions.SAVE,
                mocks["factories"]["SaveFactory"]["instance"],
            ),
        ]

        router.register.assert_has_calls(expected_registrations)
        assert router.register.call_count == len(expected_registrations)

        mocks["ipc_server_constructor"].assert_called_once()

        ipc_server_args = mocks["ipc_server_constructor"].call_args.kwargs

        assert ipc_server_args["router"] is router
        assert isinstance(
            ipc_server_args["semaphore"],
            asyncio.Semaphore,
        )
        assert ipc_server_args["command_socket"] is command_socket
        assert isinstance(
            ipc_server_args["shutdown_event"],
            asyncio.Event,
        )

        assert ipc_server_args["semaphore"]._value == 8

        ipc_server.run.assert_awaited_once_with()

        loop.remove_signal_handler.assert_has_calls(
            [
                call(signal.SIGINT),
                call(signal.SIGTERM),
            ],
        )

        command_socket.close.assert_called_once_with()
        assert not command_socket_path.exists()

    async def test_creates_each_factory_once(
        self,
        server_mocks,
    ):
        mocks = server_mocks

        await server_module.run_server(
            command_socket_path=mocks["command_socket_path"],
            max_pool_size=4,
        )

        for factory in mocks["factories"].values():
            factory["constructor"].assert_called_once_with()

    async def test_removes_stale_socket_before_binding(
        self,
        server_mocks,
    ):
        mocks = server_mocks
        command_socket_path = mocks["command_socket_path"]

        command_socket_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )
        command_socket_path.write_text(
            "stale socket",
            encoding="utf-8",
        )

        await server_module.run_server(
            command_socket_path=command_socket_path,
            max_pool_size=4,
        )

        assert not command_socket_path.exists()

        mocks["command_socket"].bind.assert_called_once_with(
            str(command_socket_path),
        )

    async def test_rejects_zero_pool_size(self):
        with pytest.raises(
            ValueError,
            match="max_pool_size must be greater than zero",
        ):
            await server_module.run_server(
                command_socket_path=Path("server.sock"),
                max_pool_size=0,
            )

    async def test_rejects_negative_pool_size(self):
        with pytest.raises(
            ValueError,
            match="max_pool_size must be greater than zero",
        ):
            await server_module.run_server(
                command_socket_path=Path("server.sock"),
                max_pool_size=-1,
            )

    async def test_cleans_up_when_server_run_fails(
        self,
        server_mocks,
    ):
        mocks = server_mocks
        error = RuntimeError("IPC server failed")

        mocks["ipc_server"].run.side_effect = error

        with pytest.raises(
            RuntimeError,
            match="IPC server failed",
        ):
            await server_module.run_server(
                command_socket_path=mocks["command_socket_path"],
                max_pool_size=4,
            )

        mocks["command_socket"].close.assert_called_once_with()

        mocks["loop"].remove_signal_handler.assert_has_calls(
            [
                call(signal.SIGINT),
                call(signal.SIGTERM),
            ],
        )

        assert not mocks["command_socket_path"].exists()

    async def test_cleans_up_when_server_task_is_cancelled(
        self,
        server_mocks,
    ):
        mocks = server_mocks

        mocks["ipc_server"].run.side_effect = asyncio.CancelledError

        with pytest.raises(asyncio.CancelledError):
            await server_module.run_server(
                command_socket_path=mocks["command_socket_path"],
                max_pool_size=4,
            )

        mocks["command_socket"].close.assert_called_once_with()

        mocks["loop"].remove_signal_handler.assert_has_calls(
            [
                call(signal.SIGINT),
                call(signal.SIGTERM),
            ],
        )

        assert not mocks["command_socket_path"].exists()

    async def test_removes_socket_when_binding_fails(
        self,
        server_mocks,
    ):
        mocks = server_mocks

        mocks["command_socket"].bind.side_effect = OSError(
            "Cannot bind socket",
        )

        with pytest.raises(
            OSError,
            match="Cannot bind socket",
        ):
            await server_module.run_server(
                command_socket_path=mocks["command_socket_path"],
                max_pool_size=4,
            )

        mocks["command_socket"].close.assert_called_once_with()

        mocks["loop"].remove_signal_handler.assert_has_calls(
            [
                call(signal.SIGINT),
                call(signal.SIGTERM),
            ],
        )

        assert not mocks["command_socket_path"].exists()
