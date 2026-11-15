from __future__ import annotations

import asyncio
import socket
from pathlib import Path

import pytest

import internal.apps.server as server_module
from internal.execution.manager import ExecutionManager
from internal.models import (
    Actors,
    SpecificationActions,
    SystemActions,
    TaskActions,
    WorkflowActions,
)


class StubRegistry:
    def __init__(self) -> None:
        self.registrations: list[tuple[Actors, object, object]] = []

    def register(
        self,
        actor: Actors,
        action: object,
        factory: object,
    ) -> None:
        self.registrations.append((actor, action, factory))


class StubIPCServer:
    def __init__(
        self,
        loop: asyncio.AbstractEventLoop,
        server_socket: socket.socket,
        registry: StubRegistry,
        execution_manager: ExecutionManager,
        shutdown_event: asyncio.Event,
        semaphore: asyncio.Semaphore,
    ) -> None:
        self.loop = loop
        self.server_socket = server_socket
        self.registry = registry
        self.execution_manager = execution_manager
        self.shutdown_event = shutdown_event
        self.semaphore = semaphore
        self.run_called = False

    async def run(self) -> None:
        self.run_called = True
        self.shutdown_event.set()


class FailingIPCServer(StubIPCServer):
    async def run(self) -> None:
        self.run_called = True
        raise RuntimeError("Server failed")


@pytest.fixture
def registry(monkeypatch: pytest.MonkeyPatch) -> StubRegistry:
    instance = StubRegistry()

    monkeypatch.setattr(
        server_module,
        "IPCRegistry",
        lambda: instance,
    )

    return instance


@pytest.fixture
def server_instances(
    monkeypatch: pytest.MonkeyPatch,
) -> list[StubIPCServer]:
    instances = []

    def create_server(**kwargs: object) -> StubIPCServer:
        server = StubIPCServer(**kwargs)
        instances.append(server)
        return server

    monkeypatch.setattr(
        server_module,
        "IPCServer",
        create_server,
    )

    return instances


@pytest.fixture
def root(tmp_path: Path) -> Path:
    return tmp_path


def test_parse_server_args_uses_defaults(
    monkeypatch: pytest.MonkeyPatch,
    root: Path,
) -> None:
    monkeypatch.setattr(
        "sys.argv",
        ["server"],
    )
    monkeypatch.setattr(
        Path,
        "cwd",
        lambda: root,
    )

    args = server_module.parse_server_args()

    assert args.socket_path == root / ".sddma.sock"
    assert args.max_concurrent_requests == 16


def test_parse_server_args_uses_custom_values(
    monkeypatch: pytest.MonkeyPatch,
    root: Path,
) -> None:
    socket_path = root / "custom.sock"

    monkeypatch.setattr(
        "sys.argv",
        [
            "server",
            "--socket-path",
            str(socket_path),
            "--max-concurrent-requests",
            "8",
        ],
    )

    args = server_module.parse_server_args()

    assert args.socket_path == socket_path
    assert args.max_concurrent_requests == 8


@pytest.mark.asyncio
async def test_run_server_rejects_zero_concurrent_requests(
    root: Path,
) -> None:
    with pytest.raises(
        ValueError,
        match="max_concurrent_requests must be greater than zero",
    ):
        await server_module.run_server(
            root / ".sddma.sock",
            0,
        )

    assert not (root / ".sddma.sock").exists()


@pytest.mark.asyncio
async def test_run_server_rejects_negative_concurrent_requests(
    root: Path,
) -> None:
    with pytest.raises(
        ValueError,
        match="max_concurrent_requests must be greater than zero",
    ):
        await server_module.run_server(
            root / ".sddma.sock",
            -1,
        )

    assert not (root / ".sddma.sock").exists()


@pytest.mark.asyncio
async def test_run_server_registers_factories(
    root: Path,
    registry: StubRegistry,
    server_instances: list[StubIPCServer],
) -> None:
    await server_module.run_server(
        root / ".sddma.sock",
        16,
    )

    assert [(actor, action) for actor, action, _ in registry.registrations] == [
        (Actors.SYSTEM, SystemActions.CHECK),
        (Actors.TASK, TaskActions.RUN),
        (Actors.WORKFLOW, WorkflowActions.RUN),
        (Actors.SPECIFICATION, SpecificationActions.GET_STATE),
        (Actors.SPECIFICATION, SpecificationActions.SELECT_NODE),
        (Actors.SPECIFICATION, SpecificationActions.GET_NODE),
        (Actors.SPECIFICATION, SpecificationActions.ADD_NODE),
        (Actors.SPECIFICATION, SpecificationActions.DELETE_NODE),
        (Actors.SPECIFICATION, SpecificationActions.UPDATE_LEAF),
        (Actors.SPECIFICATION, SpecificationActions.APPROVE_LEAF),
        (Actors.SPECIFICATION, SpecificationActions.SEND_MESSAGE),
        (Actors.SPECIFICATION, SpecificationActions.PREVIEW),
        (Actors.SPECIFICATION, SpecificationActions.SAVE),
    ]

    assert len(registry.registrations) == 13
    assert len(server_instances) == 1
    assert server_instances[0].registry is registry


@pytest.mark.asyncio
async def test_run_server_creates_socket_and_runs_server(
    root: Path,
    server_instances: list[StubIPCServer],
) -> None:
    socket_path = root / ".sddma.sock"

    await server_module.run_server(
        socket_path,
        8,
    )

    assert len(server_instances) == 1

    server = server_instances[0]

    assert server.run_called is True
    assert server.server_socket.family == socket.AF_UNIX
    assert server.server_socket.type == socket.SOCK_STREAM
    assert server.server_socket.getblocking() is False
    assert server.semaphore._value == 8
    assert server.shutdown_event.is_set()

    assert not socket_path.exists()


@pytest.mark.asyncio
async def test_run_server_creates_socket_parent_directory(
    root: Path,
    server_instances: list[StubIPCServer],
) -> None:
    socket_path = root / "nested" / "directory" / ".sddma.sock"

    await server_module.run_server(
        socket_path,
        4,
    )

    assert socket_path.parent.is_dir()
    assert len(server_instances) == 1
    assert not socket_path.exists()


@pytest.mark.asyncio
async def test_run_server_removes_stale_socket(
    root: Path,
    server_instances: list[StubIPCServer],
) -> None:
    socket_path = root / ".sddma.sock"

    stale_socket = socket.socket(
        socket.AF_UNIX,
        socket.SOCK_STREAM,
    )
    stale_socket.bind(str(socket_path))
    stale_socket.close()

    assert socket_path.exists()

    await server_module.run_server(
        socket_path,
        16,
    )

    assert len(server_instances) == 1
    assert server_instances[0].run_called is True
    assert not socket_path.exists()


@pytest.mark.asyncio
async def test_run_server_rejects_socket_already_in_use(
    root: Path,
    server_instances: list[StubIPCServer],
) -> None:
    socket_path = root / ".sddma.sock"

    active_socket = socket.socket(
        socket.AF_UNIX,
        socket.SOCK_STREAM,
    )
    active_socket.bind(str(socket_path))
    active_socket.listen()

    try:
        with pytest.raises(
            RuntimeError,
            match="IPC socket is already in use",
        ):
            await server_module.run_server(
                socket_path,
                16,
            )

        assert socket_path.exists()
        assert server_instances == []

    finally:
        active_socket.close()


@pytest.mark.asyncio
async def test_run_server_removes_socket_after_server_failure(
    root: Path,
    monkeypatch: pytest.MonkeyPatch,
    registry: StubRegistry,
) -> None:
    instances = []

    def create_server(**kwargs: object) -> FailingIPCServer:
        server = FailingIPCServer(**kwargs)
        instances.append(server)
        return server

    monkeypatch.setattr(
        server_module,
        "IPCServer",
        create_server,
    )

    socket_path = root / ".sddma.sock"

    with pytest.raises(
        RuntimeError,
        match="Server failed",
    ):
        await server_module.run_server(
            socket_path,
            16,
        )

    assert len(instances) == 1
    assert instances[0].run_called is True
    assert not socket_path.exists()
    assert instances[0].server_socket.fileno() == -1


@pytest.mark.asyncio
async def test_run_server_closes_socket_after_completion(
    root: Path,
    server_instances: list[StubIPCServer],
) -> None:
    socket_path = root / ".sddma.sock"

    await server_module.run_server(
        socket_path,
        16,
    )

    server = server_instances[0]

    assert server.server_socket.fileno() == -1
    assert not socket_path.exists()


@pytest.mark.asyncio
async def test_run_server_uses_execution_manager(
    root: Path,
    server_instances: list[StubIPCServer],
) -> None:
    await server_module.run_server(
        root / ".sddma.sock",
        16,
    )

    assert len(server_instances) == 1
    assert isinstance(
        server_instances[0].execution_manager,
        ExecutionManager,
    )
