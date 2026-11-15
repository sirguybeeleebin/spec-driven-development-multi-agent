from __future__ import annotations

import asyncio
import json
import socket
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

import internal.ipc.server as server_module
from internal.ipc.server import IPCServer
from internal.models import (
    ExecutionStatuses,
    IPCResponseStatuses,
    MessageTypes,
    TaskActions,
)
from internal.models.ipc import Actors


@dataclass
class StubContext:
    actor: Actors
    action: Any
    root: Path
    args: dict
    queue: asyncio.Queue


class StubCommand:
    async def execute(self, data: dict) -> dict:
        await data["queue"].put({"message": "started"})
        return {"result": "completed"}


class StubExecutionManager:
    def __init__(self) -> None:
        self.executions: dict[str, asyncio.Task] = {}

    def register(
        self,
        execution_id: str,
        task: asyncio.Task,
    ) -> None:
        self.executions[execution_id] = task

    def cancel(self, execution_id: str) -> None:
        task = self.executions.get(execution_id)

        if task is not None and not task.done():
            task.cancel()

    def list(self) -> list[dict]:
        return [
            {
                "id": execution_id,
                "status": (
                    "cancelled"
                    if task.cancelled()
                    else "completed"
                    if task.done() and task.exception() is None
                    else "error"
                    if task.done()
                    else "running"
                ),
            }
            for execution_id, task in self.executions.items()
        ]

    def remove(self, execution_id: str) -> None:
        self.executions.pop(execution_id, None)


class StubRegistry:
    def __init__(self) -> None:
        self.context: StubContext | None = None
        self.command = StubCommand()

    def create(self, ctx: StubContext) -> tuple[StubCommand, dict]:
        self.context = ctx

        return self.command, {
            "queue": ctx.queue,
        }


@pytest.fixture
def context_class(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(server_module, "Context", StubContext)


@pytest.fixture
def execution_manager() -> StubExecutionManager:
    return StubExecutionManager()


@pytest.fixture
def registry() -> StubRegistry:
    return StubRegistry()


@pytest.fixture
def root(tmp_path: Path) -> Path:
    return tmp_path


@pytest.fixture
def server_socket(root: Path):
    sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    sock.setblocking(False)
    sock.bind(str(root / ".sddma.sock"))
    sock.listen()

    yield sock

    sock.close()


@pytest.fixture
def shutdown_event() -> asyncio.Event:
    return asyncio.Event()


@pytest.fixture
async def server(
    server_socket: socket.socket,
    registry: StubRegistry,
    execution_manager: StubExecutionManager,
    shutdown_event: asyncio.Event,
) -> IPCServer:
    return IPCServer(
        loop=asyncio.get_running_loop(),
        server_socket=server_socket,
        registry=registry,
        execution_manager=execution_manager,
        shutdown_event=shutdown_event,
        semaphore=asyncio.Semaphore(16),
    )


async def send_request(
    root: Path,
    request: dict,
) -> tuple[asyncio.StreamReader, asyncio.StreamWriter]:
    reader, writer = await asyncio.open_unix_connection(
        path=str(root / ".sddma.sock"),
    )

    writer.write(
        json.dumps(request).encode("utf-8") + b"\n",
    )
    await writer.drain()

    return reader, writer


async def read_messages(
    reader: asyncio.StreamReader,
) -> list[dict]:
    messages = []

    while True:
        line = await asyncio.wait_for(
            reader.readline(),
            timeout=2,
        )

        if not line:
            break

        message = json.loads(line)
        messages.append(message)

        if message["type"] == MessageTypes.RESPONSE.value:
            break

    return messages


@pytest.mark.asyncio
async def test_server_handles_request(
    context_class: None,
    server: IPCServer,
    root: Path,
    registry: StubRegistry,
    execution_manager: StubExecutionManager,
    shutdown_event: asyncio.Event,
) -> None:
    server_task = asyncio.create_task(server.run())

    reader, writer = await send_request(
        root,
        {
            "request_id": "request-1",
            "actor": Actors.TASK.value,
            "action": TaskActions.RUN.value,
            "root": str(root),
            "args": {"task_id": "task-1"},
        },
    )

    messages = await read_messages(reader)

    writer.close()
    await writer.wait_closed()

    shutdown_event.set()
    await server_task

    assert [message["type"] for message in messages] == [
        MessageTypes.EVENT.value,
        MessageTypes.EVENT.value,
        MessageTypes.EVENT.value,
        MessageTypes.RESPONSE.value,
    ]

    assert messages[0]["status"] == IPCResponseStatuses.ACCEPTED.value
    assert messages[1]["status"] == ExecutionStatuses.RUNNING.value
    assert messages[2]["data"] == {"message": "started"}

    assert messages[3]["status"] == IPCResponseStatuses.COMPLETED.value
    assert messages[3]["data"] == {"result": "completed"}

    assert registry.context is not None
    assert registry.context.actor == Actors.TASK
    assert registry.context.action == TaskActions.RUN
    assert registry.context.root == root
    assert registry.context.args == {"task_id": "task-1"}
    assert isinstance(registry.context.queue, asyncio.Queue)

    assert execution_manager.list() == []


@pytest.mark.asyncio
async def test_server_returns_error_when_registry_fails(
    context_class: None,
    server_socket: socket.socket,
    root: Path,
    execution_manager: StubExecutionManager,
    shutdown_event: asyncio.Event,
) -> None:
    class FailingRegistry:
        def create(self, ctx: StubContext) -> tuple[StubCommand, dict]:
            raise ValueError("Factory error")

    server = IPCServer(
        loop=asyncio.get_running_loop(),
        server_socket=server_socket,
        registry=FailingRegistry(),
        execution_manager=execution_manager,
        shutdown_event=shutdown_event,
        semaphore=asyncio.Semaphore(16),
    )

    server_task = asyncio.create_task(server.run())

    reader, writer = await send_request(
        root,
        {
            "request_id": "request-2",
            "actor": Actors.TASK.value,
            "action": TaskActions.RUN.value,
            "root": str(root),
            "args": {},
        },
    )

    messages = await read_messages(reader)

    writer.close()
    await writer.wait_closed()

    shutdown_event.set()
    await server_task

    assert len(messages) == 1
    assert messages[0]["type"] == MessageTypes.RESPONSE.value
    assert messages[0]["status"] == IPCResponseStatuses.ERROR.value
    assert messages[0]["error"] == "Factory error"
    assert execution_manager.list() == []


@pytest.mark.asyncio
async def test_server_removes_execution_after_command_completion(
    context_class: None,
    server: IPCServer,
    root: Path,
    execution_manager: StubExecutionManager,
    shutdown_event: asyncio.Event,
) -> None:
    server_task = asyncio.create_task(server.run())

    reader, writer = await send_request(
        root,
        {
            "request_id": "request-3",
            "actor": Actors.TASK.value,
            "action": TaskActions.RUN.value,
            "root": str(root),
            "args": {},
        },
    )

    messages = await read_messages(reader)

    writer.close()
    await writer.wait_closed()

    shutdown_event.set()
    await server_task

    running_message = next(message for message in messages if message.get("status") == ExecutionStatuses.RUNNING.value)

    assert running_message["executions"] == [
        {
            "id": "request-3",
            "status": "running",
        },
    ]

    assert execution_manager.list() == []
