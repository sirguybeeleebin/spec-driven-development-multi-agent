from __future__ import annotations

import asyncio
import json
import socket
from asyncio import StreamWriter
from pathlib import Path

from internal.ipc import IPCRouter, IPCServer
from internal.models import Actions, Actors


class Command:
    async def execute(self, inputs: dict) -> dict:
        return {"value": inputs["value"]}


class OperationState:
    def __init__(self) -> None:
        self.started = asyncio.Event()
        self.cancelled = asyncio.Event()
        self.release = asyncio.Event()


class LongRunningCommand:
    def __init__(self, state: OperationState) -> None:
        self.state = state

    async def execute(self, inputs: dict) -> dict:
        self.state.started.set()

        try:
            await self.state.release.wait()

            return {
                "status": "completed",
                "execution_id": inputs["execution_id"],
            }

        finally:
            self.state.cancelled.set()


class CancelCommand:
    async def execute(self, inputs: dict) -> dict:
        return {
            "status": "cancelled",
            "execution_id": inputs["execution_id"],
        }


class Factory:
    def __init__(
        self,
        command: Command | LongRunningCommand | CancelCommand,
    ) -> None:
        self.command = command

    def create_components(
        self,
        args: dict,
        writer: StreamWriter,
    ) -> Command | LongRunningCommand | CancelCommand:
        return self.command

    def create_inputs(self, args: dict) -> dict:
        return args


async def start_server(
    socket_path: Path,
    router: IPCRouter,
    shutdown_event: asyncio.Event,
) -> tuple[IPCServer, socket.socket, asyncio.Task[None]]:
    command_socket = socket.socket(
        socket.AF_UNIX,
        socket.SOCK_STREAM,
    )

    command_socket.bind(str(socket_path))
    command_socket.listen()
    command_socket.setblocking(False)

    server = IPCServer(
        router=router,
        semaphore=asyncio.Semaphore(2),
        command_socket=command_socket,
        shutdown_event=shutdown_event,
    )

    server_task = asyncio.create_task(server.run())

    return server, command_socket, server_task


async def connect_client(
    socket_path: Path,
) -> tuple[asyncio.StreamReader, StreamWriter]:
    for _ in range(100):
        try:
            return await asyncio.open_unix_connection(str(socket_path))
        except (FileNotFoundError, ConnectionRefusedError):
            await asyncio.sleep(0.01)

    raise TimeoutError(f"Could not connect to server: {socket_path}")


async def send_request(
    writer: StreamWriter,
    reader: asyncio.StreamReader,
    request: dict,
) -> dict:
    writer.write(
        json.dumps(request).encode() + b"\n",
    )
    await writer.drain()

    line = await asyncio.wait_for(
        reader.readline(),
        timeout=3,
    )

    if not line:
        raise ConnectionError("Server closed the connection")

    return json.loads(line)


async def close_client(writer: StreamWriter) -> None:
    writer.close()
    await writer.wait_closed()


def test_server_returns_command_result(tmp_path: Path) -> None:
    async def scenario() -> None:
        socket_path = tmp_path / "server.sock"
        shutdown_event = asyncio.Event()

        router = IPCRouter()
        router.register(
            Actors.TASK,
            Actions.RUN,
            Factory(Command()),
        )

        _, command_socket, server_task = await start_server(
            socket_path,
            router,
            shutdown_event,
        )

        reader, writer = await connect_client(socket_path)

        try:
            response = await send_request(
                writer,
                reader,
                {
                    "actor": Actors.TASK,
                    "action": Actions.RUN,
                    "args": [
                        {
                            "key": "execution_id",
                            "value": "execution-1",
                        },
                        {
                            "key": "value",
                            "value": "test",
                        },
                    ],
                },
            )

            assert response == {
                "type": "result",
                "data": {
                    "value": "test",
                },
            }

        finally:
            await close_client(writer)

            shutdown_event.set()

            await asyncio.wait_for(
                server_task,
                timeout=3,
            )

            command_socket.close()

    asyncio.run(scenario())


def test_server_cancels_running_operation(tmp_path: Path) -> None:
    async def scenario() -> None:
        socket_path = tmp_path / "server.sock"
        shutdown_event = asyncio.Event()
        state = OperationState()

        router = IPCRouter()

        router.register(
            Actors.TASK,
            Actions.RUN,
            Factory(LongRunningCommand(state)),
        )
        router.register(
            Actors.TASK,
            Actions.CANCEL,
            Factory(CancelCommand()),
        )

        _, command_socket, server_task = await start_server(
            socket_path,
            router,
            shutdown_event,
        )

        run_reader, run_writer = await connect_client(socket_path)
        cancel_reader, cancel_writer = await connect_client(socket_path)

        run_request = asyncio.create_task(
            send_request(
                run_writer,
                run_reader,
                {
                    "actor": Actors.TASK,
                    "action": Actions.RUN,
                    "args": [
                        {
                            "key": "execution_id",
                            "value": "execution-1",
                        },
                    ],
                },
            ),
        )

        try:
            await asyncio.wait_for(
                state.started.wait(),
                timeout=3,
            )

            cancel_response = await send_request(
                cancel_writer,
                cancel_reader,
                {
                    "actor": Actors.TASK,
                    "action": Actions.CANCEL,
                    "args": [
                        {
                            "key": "execution_id",
                            "value": "execution-1",
                        },
                    ],
                },
            )

            run_response = await asyncio.wait_for(
                run_request,
                timeout=3,
            )

            assert state.cancelled.is_set()

            assert run_response == {
                "type": "result",
                "data": {
                    "status": "cancelled",
                    "execution_id": "execution-1",
                },
            }

            assert cancel_response == {
                "type": "result",
                "data": {
                    "status": "cancelled",
                    "execution_id": "execution-1",
                },
            }

        finally:
            if not run_request.done():
                run_request.cancel()

            await asyncio.gather(
                run_request,
                return_exceptions=True,
            )

            await close_client(run_writer)
            await close_client(cancel_writer)

            shutdown_event.set()

            await asyncio.wait_for(
                server_task,
                timeout=3,
            )

            command_socket.close()

    asyncio.run(scenario())


def test_server_cancels_operations_on_shutdown(tmp_path: Path) -> None:
    async def scenario() -> None:
        socket_path = tmp_path / "server.sock"
        shutdown_event = asyncio.Event()
        state = OperationState()

        router = IPCRouter()
        router.register(
            Actors.TASK,
            Actions.RUN,
            Factory(LongRunningCommand(state)),
        )

        _, command_socket, server_task = await start_server(
            socket_path,
            router,
            shutdown_event,
        )

        reader, writer = await connect_client(socket_path)

        run_request = asyncio.create_task(
            send_request(
                writer,
                reader,
                {
                    "actor": Actors.TASK,
                    "action": Actions.RUN,
                    "args": [
                        {
                            "key": "execution_id",
                            "value": "execution-2",
                        },
                    ],
                },
            ),
        )

        try:
            await asyncio.wait_for(
                state.started.wait(),
                timeout=3,
            )

            shutdown_event.set()

            response = await asyncio.wait_for(
                run_request,
                timeout=3,
            )

            assert state.cancelled.is_set()

            assert response == {
                "type": "result",
                "data": {
                    "status": "cancelled",
                    "execution_id": "execution-2",
                },
            }

            await asyncio.wait_for(
                server_task,
                timeout=3,
            )

        finally:
            if not run_request.done():
                run_request.cancel()

            await asyncio.gather(
                run_request,
                return_exceptions=True,
            )

            await close_client(writer)

            if not server_task.done():
                shutdown_event.set()

                await asyncio.wait_for(
                    server_task,
                    timeout=3,
                )

            command_socket.close()

    asyncio.run(scenario())
