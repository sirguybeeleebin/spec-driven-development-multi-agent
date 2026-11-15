from __future__ import annotations

import asyncio
import json
import socket
from pathlib import Path
from typing import Protocol

from internal.models import (
    Actors,
    ExecutionActions,
    ExecutionStatuses,
    IPCResponseStatuses,
    MessageTypes,
    SpecificationActions,
    SystemActions,
    TaskActions,
    WorkflowActions,
)


class Command(Protocol):
    async def execute(self, data: dict) -> dict: ...


class ExecutionManager(Protocol):
    def register(
        self,
        execution_id: str,
        task: asyncio.Task,
    ) -> None: ...

    def cancel(self, execution_id: str) -> None: ...

    def list(self) -> list[dict]: ...

    def remove(self, execution_id: str) -> None: ...


class Context(Protocol):
    @property
    def actor(self) -> Actors: ...

    @property
    def action(
        self,
    ) -> SystemActions | TaskActions | WorkflowActions | ExecutionActions | SpecificationActions: ...

    @property
    def root(self) -> Path: ...

    @property
    def args(self) -> dict: ...

    @property
    def queue(self) -> asyncio.Queue: ...


class Factory(Protocol):
    def create(
        self,
        ctx: Context,
    ) -> tuple[Command, dict]: ...


class IPCRegistry(Protocol):
    def create(
        self,
        ctx: Context,
    ) -> tuple[Command, dict]: ...


class IPCServer:
    def __init__(
        self,
        loop: asyncio.AbstractEventLoop,
        server_socket: socket.socket,
        registry: IPCRegistry,
        execution_manager: ExecutionManager,
        shutdown_event: asyncio.Event,
        semaphore: asyncio.Semaphore,
    ) -> None:
        self._loop = loop
        self._server_socket = server_socket
        self._registry = registry
        self._execution_manager = execution_manager
        self._shutdown_event = shutdown_event
        self._semaphore = semaphore

    async def run(self) -> None:
        async def handle_connection(client_socket: socket.socket) -> None:
            reader, writer = await asyncio.open_connection(sock=client_socket)

            async def send(message: dict) -> None:
                writer.write(
                    json.dumps(
                        message,
                        ensure_ascii=False,
                    ).encode("utf-8")
                    + b"\n",
                )
                await writer.drain()

            async def handle_request(request: dict) -> None:
                request_id = request["request_id"]
                actor = Actors(request["actor"])

                action = {
                    Actors.SYSTEM: SystemActions,
                    Actors.TASK: TaskActions,
                    Actors.WORKFLOW: WorkflowActions,
                    Actors.EXECUTION: ExecutionActions,
                    Actors.SPECIFICATION: SpecificationActions,
                }[actor](request["action"])

                if actor == Actors.EXECUTION:
                    match action:
                        case ExecutionActions.LIST:
                            await send(
                                {
                                    "type": MessageTypes.RESPONSE.value,
                                    "request_id": request_id,
                                    "status": IPCResponseStatuses.COMPLETED.value,
                                    "data": self._execution_manager.list(),
                                },
                            )
                            return

                        case ExecutionActions.CANCEL:
                            execution_id = request["args"]["execution_id"]
                            self._execution_manager.cancel(execution_id)

                            await send(
                                {
                                    "type": MessageTypes.RESPONSE.value,
                                    "request_id": request_id,
                                    "status": IPCResponseStatuses.COMPLETED.value,
                                    "data": {
                                        "execution_id": execution_id,
                                    },
                                    "executions": self._execution_manager.list(),
                                },
                            )
                            return

                command_task: asyncio.Task[dict] | None = None
                registered = False

                try:
                    queue: asyncio.Queue[dict] = asyncio.Queue()

                    context = Context(
                        actor=actor,
                        action=action,
                        root=Path(request["root"]),
                        args=request["args"],
                        queue=queue,
                    )

                    command, data = self._registry.create(context)

                    await send(
                        {
                            "type": MessageTypes.EVENT.value,
                            "request_id": request_id,
                            "status": IPCResponseStatuses.ACCEPTED.value,
                            "executions": self._execution_manager.list(),
                        },
                    )

                    async with self._semaphore:
                        command_task = asyncio.create_task(
                            command.execute(data),
                            name=f"ipc-command-{request_id}",
                        )

                        self._execution_manager.register(
                            execution_id=request_id,
                            task=command_task,
                        )
                        registered = True

                        await send(
                            {
                                "type": MessageTypes.EVENT.value,
                                "request_id": request_id,
                                "status": ExecutionStatuses.RUNNING.value,
                                "executions": self._execution_manager.list(),
                            },
                        )

                        while not command_task.done():
                            event_task = asyncio.create_task(queue.get())

                            done, _ = await asyncio.wait(
                                {
                                    command_task,
                                    event_task,
                                },
                                return_when=asyncio.FIRST_COMPLETED,
                            )

                            if event_task in done:
                                await send(
                                    {
                                        "type": MessageTypes.EVENT.value,
                                        "request_id": request_id,
                                        "data": event_task.result(),
                                    },
                                )
                            else:
                                event_task.cancel()
                                await asyncio.gather(
                                    event_task,
                                    return_exceptions=True,
                                )

                        while not queue.empty():
                            await send(
                                {
                                    "type": MessageTypes.EVENT.value,
                                    "request_id": request_id,
                                    "data": queue.get_nowait(),
                                },
                            )

                        if command_task.cancelled():
                            await send(
                                {
                                    "type": MessageTypes.RESPONSE.value,
                                    "request_id": request_id,
                                    "status": ExecutionStatuses.CANCELLED.value,
                                    "executions": self._execution_manager.list(),
                                },
                            )
                            return

                        result = command_task.result()

                        await send(
                            {
                                "type": MessageTypes.RESPONSE.value,
                                "request_id": request_id,
                                "status": IPCResponseStatuses.COMPLETED.value,
                                "data": result,
                                "executions": self._execution_manager.list(),
                            },
                        )

                except asyncio.CancelledError:
                    if command_task is not None and not command_task.done():
                        command_task.cancel()
                        await asyncio.gather(
                            command_task,
                            return_exceptions=True,
                        )
                    raise

                except Exception as error:
                    await send(
                        {
                            "type": MessageTypes.RESPONSE.value,
                            "request_id": request_id,
                            "status": IPCResponseStatuses.ERROR.value,
                            "error": str(error),
                            "executions": self._execution_manager.list(),
                        },
                    )

                finally:
                    if registered:
                        self._execution_manager.remove(request_id)

                    if command_task is not None and not command_task.done():
                        command_task.cancel()
                        await asyncio.gather(
                            command_task,
                            return_exceptions=True,
                        )

            try:
                while not self._shutdown_event.is_set():
                    line = await reader.readline()

                    if not line:
                        break

                    if not line.strip():
                        continue

                    request = json.loads(line)
                    await handle_request(request)

            except asyncio.CancelledError:
                raise

            except (
                ConnectionError,
                BrokenPipeError,
                ConnectionResetError,
            ):
                pass

            except Exception:
                pass

            finally:
                writer.close()

                try:
                    await writer.wait_closed()
                except OSError:
                    pass

        shutdown_task = asyncio.create_task(
            self._shutdown_event.wait(),
            name="ipc-server-shutdown",
        )
        connection_tasks: set[asyncio.Task] = set()

        try:
            while not self._shutdown_event.is_set():
                accept_task = self._loop.create_task(
                    self._loop.sock_accept(self._server_socket),
                )

                done, _ = await asyncio.wait(
                    {
                        accept_task,
                        shutdown_task,
                    },
                    return_when=asyncio.FIRST_COMPLETED,
                )

                if shutdown_task in done:
                    accept_task.cancel()
                    await asyncio.gather(
                        accept_task,
                        return_exceptions=True,
                    )
                    break

                client_socket, _ = accept_task.result()

                task = self._loop.create_task(
                    handle_connection(client_socket),
                )
                connection_tasks.add(task)
                task.add_done_callback(connection_tasks.discard)

        finally:
            for task in connection_tasks:
                task.cancel()

            await asyncio.gather(
                *connection_tasks,
                return_exceptions=True,
            )

            shutdown_task.cancel()
            await asyncio.gather(
                shutdown_task,
                return_exceptions=True,
            )
