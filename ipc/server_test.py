from __future__ import annotations

import asyncio
import json
import socket
from pathlib import Path

from context import Context
from ipc.registry import IPCRegistry
from ipc.server import IPCServer
from models import (
    Actors,
    ExecutionActions,
    ExecutionStatuses,
    IPCResponseStatuses,
    MessageTypes,
    SystemActions,
)


class InMemoryExecutionManager:
    def __init__(self) -> None:
        self.tasks: dict[str, asyncio.Task] = {}

    def register(self, execution_id: str, task: asyncio.Task) -> None:
        self.tasks[execution_id] = task

    def cancel(self, execution_id: str) -> None:
        task = self.tasks.get(execution_id)

        if task is not None:
            task.cancel()

    def list(self) -> list[dict]:
        return [
            {
                "execution_id": execution_id,
                "status": (ExecutionStatuses.RUNNING.value if not task.done() else ExecutionStatuses.COMPLETED.value),
            }
            for execution_id, task in self.tasks.items()
        ]

    def remove(self, execution_id: str) -> None:
        self.tasks.pop(execution_id, None)


class StubCommand:
    def __init__(
        self,
        result: dict | None = None,
        error: Exception | None = None,
    ) -> None:
        self.result = result or {}
        self.error = error
        self.queue: asyncio.Queue | None = None
        self.received_data: dict | None = None

    async def execute(self, data: dict) -> dict:
        self.received_data = data

        if self.queue is not None:
            await self.queue.put({"event": "started"})

        if self.error is not None:
            raise self.error

        return self.result


class BlockingCommand:
    def __init__(self, started: asyncio.Event) -> None:
        self.started = started

    async def execute(self, data: dict) -> dict:
        self.started.set()
        await asyncio.Future()
        return {}


def create_handler(
    command: StubCommand | BlockingCommand,
    data: dict | None = None,
):
    def handler(ctx: Context) -> tuple:
        if isinstance(command, StubCommand):
            command.queue = ctx.queue

        return command, data or {}

    return handler


async def create_server_socket(socket_path: Path) -> socket.socket:
    server_socket = socket.socket(
        socket.AF_UNIX,
        socket.SOCK_STREAM,
    )
    server_socket.setblocking(False)
    server_socket.bind(str(socket_path))
    server_socket.listen()

    return server_socket


async def start_server(
    socket_path: Path,
    registry: IPCRegistry,
    execution_manager: InMemoryExecutionManager,
) -> tuple[IPCServer, asyncio.Task, asyncio.Event]:
    loop = asyncio.get_running_loop()
    server_socket = await create_server_socket(socket_path)
    shutdown_event = asyncio.Event()

    server = IPCServer(
        loop=loop,
        server_socket=server_socket,
        registry=registry,
        execution_manager=execution_manager,
        shutdown_event=shutdown_event,
        semaphore=asyncio.Semaphore(4),
    )

    task = asyncio.create_task(server.run())

    return server, task, shutdown_event


async def send_request(
    socket_path: Path,
    request: dict,
) -> list[dict]:
    reader, writer = await asyncio.open_unix_connection(str(socket_path))

    try:
        writer.write(
            json.dumps(request, ensure_ascii=False).encode("utf-8") + b"\n",
        )
        await writer.drain()

        responses = []

        while True:
            line = await reader.readline()

            if not line:
                break

            response = json.loads(line)
            responses.append(response)

            if response["type"] == MessageTypes.RESPONSE.value:
                break

        return responses
    finally:
        writer.close()
        await writer.wait_closed()


async def stop_server(
    server: IPCServer,
    task: asyncio.Task,
    shutdown_event: asyncio.Event,
) -> None:
    shutdown_event.set()
    await task
    server._server_socket.close()


def create_request(
    request_id: str = "request-1",
    actor: Actors = Actors.SYSTEM,
    action: str = SystemActions.CHECK.value,
    args: dict | None = None,
) -> dict:
    return {
        "type": MessageTypes.REQUEST.value,
        "request_id": request_id,
        "actor": actor.value,
        "action": action,
        "root": "/workspace",
        "args": args or {},
    }


def test_run_executes_registered_command(tmp_path: Path) -> None:
    async def check() -> None:
        registry = IPCRegistry()
        execution_manager = InMemoryExecutionManager()
        command = StubCommand(result={"result": "success"})

        registry.register(
            Actors.SYSTEM,
            SystemActions.CHECK,
            create_handler(command),
        )

        socket_path = tmp_path / ".sddma.sock"
        server, task, shutdown_event = await start_server(
            socket_path,
            registry,
            execution_manager,
        )

        try:
            responses = await send_request(
                socket_path,
                create_request(),
            )

            assert [response["type"] for response in responses] == [
                MessageTypes.EVENT.value,
                MessageTypes.EVENT.value,
                MessageTypes.EVENT.value,
                MessageTypes.RESPONSE.value,
            ]

            assert responses[0]["status"] == IPCResponseStatuses.ACCEPTED.value
            assert responses[1]["status"] == ExecutionStatuses.RUNNING.value
            assert responses[2]["data"] == {"event": "started"}

            assert responses[3]["status"] == IPCResponseStatuses.COMPLETED.value
            assert responses[3]["data"] == {"result": "success"}

            assert command.received_data == {}
            assert execution_manager.tasks == {}
        finally:
            await stop_server(server, task, shutdown_event)

    asyncio.run(check())


def test_run_passes_handler_data_to_command(tmp_path: Path) -> None:
    async def check() -> None:
        registry = IPCRegistry()
        execution_manager = InMemoryExecutionManager()

        data = {
            "name": "User Management",
            "enabled": True,
        }
        command = StubCommand(result={"saved": True})

        registry.register(
            Actors.SYSTEM,
            SystemActions.CHECK,
            create_handler(command, data),
        )

        socket_path = tmp_path / ".sddma.sock"
        server, task, shutdown_event = await start_server(
            socket_path,
            registry,
            execution_manager,
        )

        try:
            responses = await send_request(
                socket_path,
                create_request(),
            )

            assert command.received_data == data
            assert responses[-1]["data"] == {"saved": True}
        finally:
            await stop_server(server, task, shutdown_event)

    asyncio.run(check())


def test_run_sends_command_events(tmp_path: Path) -> None:
    async def check() -> None:
        registry = IPCRegistry()
        execution_manager = InMemoryExecutionManager()
        command = StubCommand(result={"completed": True})

        registry.register(
            Actors.SYSTEM,
            SystemActions.CHECK,
            create_handler(command),
        )

        socket_path = tmp_path / ".sddma.sock"
        server, task, shutdown_event = await start_server(
            socket_path,
            registry,
            execution_manager,
        )

        try:
            responses = await send_request(
                socket_path,
                create_request(),
            )

            event_responses = [
                response
                for response in responses
                if response["type"] == MessageTypes.EVENT.value and "data" in response
            ]

            assert event_responses == [
                {
                    "type": MessageTypes.EVENT.value,
                    "request_id": "request-1",
                    "data": {"event": "started"},
                },
            ]
        finally:
            await stop_server(server, task, shutdown_event)

    asyncio.run(check())


def test_run_returns_command_error(tmp_path: Path) -> None:
    async def check() -> None:
        registry = IPCRegistry()
        execution_manager = InMemoryExecutionManager()
        command = StubCommand(error=ValueError("Command failed"))

        registry.register(
            Actors.SYSTEM,
            SystemActions.CHECK,
            create_handler(command),
        )

        socket_path = tmp_path / ".sddma.sock"
        server, task, shutdown_event = await start_server(
            socket_path,
            registry,
            execution_manager,
        )

        try:
            responses = await send_request(
                socket_path,
                create_request(),
            )

            assert responses[-1] == {
                "type": MessageTypes.RESPONSE.value,
                "request_id": "request-1",
                "status": IPCResponseStatuses.ERROR.value,
                "error": "Command failed",
                "executions": [
                    {
                        "execution_id": "request-1",
                        "status": ExecutionStatuses.COMPLETED.value,
                    },
                ],
            }
            assert execution_manager.tasks == {}
        finally:
            await stop_server(server, task, shutdown_event)

    asyncio.run(check())


def test_run_returns_registry_error(tmp_path: Path) -> None:
    async def check() -> None:
        registry = IPCRegistry()
        execution_manager = InMemoryExecutionManager()

        socket_path = tmp_path / ".sddma.sock"
        server, task, shutdown_event = await start_server(
            socket_path,
            registry,
            execution_manager,
        )

        try:
            responses = await send_request(
                socket_path,
                create_request(),
            )

            assert responses[-1]["type"] == MessageTypes.RESPONSE.value
            assert responses[-1]["status"] == IPCResponseStatuses.ERROR.value
            assert "SYSTEM" in responses[-1]["error"]
            assert execution_manager.tasks == {}
        finally:
            await stop_server(server, task, shutdown_event)

    asyncio.run(check())


def test_execution_list_returns_executions(tmp_path: Path) -> None:
    async def check() -> None:
        registry = IPCRegistry()
        execution_manager = InMemoryExecutionManager()

        socket_path = tmp_path / ".sddma.sock"
        server, task, shutdown_event = await start_server(
            socket_path,
            registry,
            execution_manager,
        )

        try:
            responses = await send_request(
                socket_path,
                create_request(
                    actor=Actors.EXECUTION,
                    action=ExecutionActions.LIST.value,
                ),
            )

            assert responses == [
                {
                    "type": MessageTypes.RESPONSE.value,
                    "request_id": "request-1",
                    "status": IPCResponseStatuses.COMPLETED.value,
                    "data": [],
                },
            ]
        finally:
            await stop_server(server, task, shutdown_event)

    asyncio.run(check())


def test_execution_cancel_cancels_registered_task(tmp_path: Path) -> None:
    async def check() -> None:
        registry = IPCRegistry()
        execution_manager = InMemoryExecutionManager()
        started = asyncio.Event()
        command = BlockingCommand(started)

        registry.register(
            Actors.SYSTEM,
            SystemActions.CHECK,
            create_handler(command),
        )

        socket_path = tmp_path / ".sddma.sock"
        server, server_task, shutdown_event = await start_server(
            socket_path,
            registry,
            execution_manager,
        )

        reader, writer = await asyncio.open_unix_connection(
            str(socket_path),
        )

        try:
            writer.write(
                json.dumps(create_request()).encode("utf-8") + b"\n",
            )
            await writer.drain()

            accepted = json.loads(await reader.readline())
            running = json.loads(await reader.readline())

            assert accepted["status"] == IPCResponseStatuses.ACCEPTED.value
            assert running["status"] == ExecutionStatuses.RUNNING.value

            await asyncio.wait_for(started.wait(), timeout=1)

            cancel_responses = await send_request(
                socket_path,
                create_request(
                    request_id="cancel-1",
                    actor=Actors.EXECUTION,
                    action=ExecutionActions.CANCEL.value,
                    args={"execution_id": "request-1"},
                ),
            )

            assert cancel_responses == [
                {
                    "type": MessageTypes.RESPONSE.value,
                    "request_id": "cancel-1",
                    "status": IPCResponseStatuses.COMPLETED.value,
                    "data": {
                        "execution_id": "request-1",
                    },
                    "executions": [
                        {
                            "execution_id": "request-1",
                            "status": ExecutionStatuses.RUNNING.value,
                        },
                    ],
                },
            ]

            response = json.loads(
                await asyncio.wait_for(reader.readline(), timeout=1),
            )

            assert response["type"] == MessageTypes.RESPONSE.value
            assert response["request_id"] == "request-1"
            assert response["status"] == ExecutionStatuses.CANCELLED.value
            assert execution_manager.tasks == {}
        finally:
            writer.close()
            await writer.wait_closed()
            await stop_server(server, server_task, shutdown_event)

    asyncio.run(check())


def test_run_handles_multiple_requests(tmp_path: Path) -> None:
    async def check() -> None:
        registry = IPCRegistry()
        execution_manager = InMemoryExecutionManager()
        command = StubCommand(result={"ok": True})

        registry.register(
            Actors.SYSTEM,
            SystemActions.CHECK,
            create_handler(command),
        )

        socket_path = tmp_path / ".sddma.sock"
        server, task, shutdown_event = await start_server(
            socket_path,
            registry,
            execution_manager,
        )

        try:
            first = await send_request(
                socket_path,
                create_request("request-1"),
            )
            second = await send_request(
                socket_path,
                create_request("request-2"),
            )

            assert first[-1]["request_id"] == "request-1"
            assert second[-1]["request_id"] == "request-2"
            assert first[-1]["data"] == {"ok": True}
            assert second[-1]["data"] == {"ok": True}
            assert execution_manager.tasks == {}
        finally:
            await stop_server(server, task, shutdown_event)

    asyncio.run(check())


def test_run_stops_when_shutdown_is_requested(tmp_path: Path) -> None:
    async def check() -> None:
        registry = IPCRegistry()
        execution_manager = InMemoryExecutionManager()

        socket_path = tmp_path / ".sddma.sock"
        server, task, shutdown_event = await start_server(
            socket_path,
            registry,
            execution_manager,
        )

        shutdown_event.set()

        await asyncio.wait_for(task, timeout=1)

        server._server_socket.close()

        assert task.done()

    asyncio.run(check())
