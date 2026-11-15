from __future__ import annotations

import asyncio
import json
import socket
from pathlib import Path
from typing import Protocol

from context import Context
from models import (
    Actors,
    ExecutionActions,
    ExecutionStatuses,
    IPCResponseStatuses,
    MessageTypes,
    SystemActions,
    SystemDesignActions,
    TaskActions,
    TaskGraphActions,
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
        print("[SERVER] IPC server started.", flush=True)
        print(
            f"[SERVER] Listening on socket: {self._server_socket.getsockname()}",
            flush=True,
        )

        async def handle_connection(client_socket: socket.socket) -> None:
            client_address = client_socket.getpeername()

            print(
                f"[CONNECTION] Client connected: {client_address}",
                flush=True,
            )

            reader, writer = await asyncio.open_connection(sock=client_socket)

            async def send(message: dict) -> None:
                print(
                    f"[IPC SEND] Sending message: {message}",
                    flush=True,
                )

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

                print(
                    f"[REQUEST] Received request: {request_id}",
                    flush=True,
                )
                print(
                    f"[REQUEST] Payload: {request}",
                    flush=True,
                )

                actor = Actors(request["actor"])
                action = {
                    Actors.SYSTEM: SystemActions,
                    Actors.SYSTEM_DESIGNER: SystemDesignActions,
                    Actors.TASK: TaskActions,
                    Actors.WORKFLOW: TaskGraphActions,
                    Actors.EXECUTION: ExecutionActions,
                }[actor](request["action"])

                print(
                    f"[REQUEST] Resolved actor: {actor.value}",
                    flush=True,
                )
                print(
                    f"[REQUEST] Resolved action: {action.value}",
                    flush=True,
                )

                if actor == Actors.EXECUTION:
                    match action:
                        case ExecutionActions.LIST:
                            print(
                                "[EXECUTION] Listing active executions.",
                                flush=True,
                            )

                            executions = self._execution_manager.list()

                            await send(
                                {
                                    "type": MessageTypes.RESPONSE.value,
                                    "request_id": request_id,
                                    "status": IPCResponseStatuses.COMPLETED.value,
                                    "data": executions,
                                },
                            )

                            print(
                                f"[EXECUTION] Returned {len(executions)} executions.",
                                flush=True,
                            )
                            return

                        case ExecutionActions.CANCEL:
                            execution_id = request["args"]["execution_id"]

                            print(
                                f"[EXECUTION] Cancellation requested: {execution_id}",
                                flush=True,
                            )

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

                            print(
                                f"[EXECUTION] Cancellation request processed: {execution_id}",
                                flush=True,
                            )
                            return

                command_task: asyncio.Task[dict] | None = None
                registered = False

                try:
                    print(
                        f"[COMMAND] Creating command context: {request_id}",
                        flush=True,
                    )

                    queue: asyncio.Queue = asyncio.Queue()

                    context = Context(
                        actor=actor,
                        action=action,
                        root=Path(request["root"]),
                        args=request["args"],
                        queue=queue,
                    )

                    print(
                        f"[COMMAND] Project root: {context.root}",
                        flush=True,
                    )
                    print(
                        "[COMMAND] Creating command through IPC registry.",
                        flush=True,
                    )

                    command, data = self._registry.create(context)

                    print(
                        f"[COMMAND] Command created: {type(command).__name__}",
                        flush=True,
                    )
                    print(
                        f"[COMMAND] Command data: {data}",
                        flush=True,
                    )

                    await send(
                        {
                            "type": MessageTypes.EVENT.value,
                            "request_id": request_id,
                            "status": IPCResponseStatuses.ACCEPTED.value,
                            "executions": self._execution_manager.list(),
                        },
                    )

                    print(
                        f"[EXECUTION] Request accepted: {request_id}",
                        flush=True,
                    )

                    async with self._semaphore:
                        print(
                            f"[EXECUTION] Concurrency slot acquired: {request_id}",
                            flush=True,
                        )

                        command_task = asyncio.create_task(
                            command.execute(data),
                            name=f"ipc-command-{request_id}",
                        )

                        self._execution_manager.register(
                            execution_id=request_id,
                            task=command_task,
                        )
                        registered = True

                        print(
                            f"[EXECUTION] Execution registered: {request_id}",
                            flush=True,
                        )
                        print(
                            f"[EXECUTION] Command started: {type(command).__name__}",
                            flush=True,
                        )

                        await send(
                            {
                                "type": MessageTypes.EVENT.value,
                                "request_id": request_id,
                                "status": ExecutionStatuses.RUNNING.value,
                                "executions": self._execution_manager.list(),
                            },
                        )

                        print(
                            f"[EXECUTION] Execution status: {ExecutionStatuses.RUNNING.value}",
                            flush=True,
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
                                event = event_task.result()

                                print(
                                    f"[EVENT] Command event received: {request_id}",
                                    flush=True,
                                )
                                print(
                                    f"[EVENT] Event data: {event}",
                                    flush=True,
                                )

                                await send(
                                    {
                                        "type": MessageTypes.EVENT.value,
                                        "request_id": request_id,
                                        "data": event,
                                    },
                                )
                            else:
                                event_task.cancel()
                                await asyncio.gather(
                                    event_task,
                                    return_exceptions=True,
                                )

                        print(
                            f"[EXECUTION] Command task finished: {request_id}",
                            flush=True,
                        )

                        while not queue.empty():
                            event = queue.get_nowait()

                            print(
                                f"[EVENT] Sending pending event: {request_id}",
                                flush=True,
                            )
                            print(
                                f"[EVENT] Event data: {event}",
                                flush=True,
                            )

                            await send(
                                {
                                    "type": MessageTypes.EVENT.value,
                                    "request_id": request_id,
                                    "data": event,
                                },
                            )

                        if command_task.cancelled():
                            print(
                                f"[EXECUTION] Command was cancelled: {request_id}",
                                flush=True,
                            )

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

                        print(
                            f"[EXECUTION] Command completed successfully: {request_id}",
                            flush=True,
                        )
                        print(
                            f"[EXECUTION] Command result: {result}",
                            flush=True,
                        )

                        await send(
                            {
                                "type": MessageTypes.RESPONSE.value,
                                "request_id": request_id,
                                "status": IPCResponseStatuses.COMPLETED.value,
                                "data": result,
                                "executions": self._execution_manager.list(),
                            },
                        )

                        print(
                            f"[RESPONSE] Completion response sent: {request_id}",
                            flush=True,
                        )

                except asyncio.CancelledError:
                    print(
                        f"[EXECUTION] Request handling cancelled: {request_id}",
                        flush=True,
                    )

                    if command_task is not None and not command_task.done():
                        print(
                            f"[EXECUTION] Cancelling command task: {request_id}",
                            flush=True,
                        )

                        command_task.cancel()
                        await asyncio.gather(
                            command_task,
                            return_exceptions=True,
                        )

                    raise

                except Exception as error:
                    print(
                        f"[ERROR] Request failed: {request_id}",
                        flush=True,
                    )
                    print(
                        f"[ERROR] Exception type: {type(error).__name__}",
                        flush=True,
                    )
                    print(
                        f"[ERROR] Exception message: {error}",
                        flush=True,
                    )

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
                        print(
                            f"[EXECUTION] Removing execution: {request_id}",
                            flush=True,
                        )
                        self._execution_manager.remove(request_id)

                    if command_task is not None and not command_task.done():
                        print(
                            f"[EXECUTION] Cleaning up unfinished command task: {request_id}",
                            flush=True,
                        )

                        command_task.cancel()
                        await asyncio.gather(
                            command_task,
                            return_exceptions=True,
                        )

                    print(
                        f"[REQUEST] Request handling finished: {request_id}",
                        flush=True,
                    )

            try:
                while not self._shutdown_event.is_set():
                    line = await reader.readline()

                    if not line:
                        print(
                            f"[CONNECTION] Client disconnected: {client_address}",
                            flush=True,
                        )
                        break

                    if not line.strip():
                        continue

                    print(
                        f"[IPC RECEIVE] Raw request received: {line.decode('utf-8').strip()}",
                        flush=True,
                    )

                    request = json.loads(line)
                    await handle_request(request)

            except asyncio.CancelledError:
                print(
                    f"[CONNECTION] Connection handler cancelled: {client_address}",
                    flush=True,
                )
                raise

            except (
                ConnectionError,
                BrokenPipeError,
                ConnectionResetError,
            ) as error:
                print(
                    f"[CONNECTION] Connection error: {client_address}: {error}",
                    flush=True,
                )

            except Exception as error:
                print(
                    f"[ERROR] Connection handler failed: {client_address}",
                    flush=True,
                )
                print(
                    f"[ERROR] Exception type: {type(error).__name__}",
                    flush=True,
                )
                print(
                    f"[ERROR] Exception message: {error}",
                    flush=True,
                )

            finally:
                print(
                    f"[CONNECTION] Closing connection: {client_address}",
                    flush=True,
                )

                writer.close()

                try:
                    await writer.wait_closed()
                except OSError as error:
                    print(
                        f"[CONNECTION] Error while closing connection: {error}",
                        flush=True,
                    )

                print(
                    f"[CONNECTION] Connection closed: {client_address}",
                    flush=True,
                )

        shutdown_task = asyncio.create_task(
            self._shutdown_event.wait(),
            name="ipc-server-shutdown",
        )
        connection_tasks: set[asyncio.Task] = set()

        try:
            print(
                "[SERVER] Waiting for incoming client connections.",
                flush=True,
            )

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
                    print(
                        "[SERVER] Shutdown signal received.",
                        flush=True,
                    )

                    accept_task.cancel()
                    await asyncio.gather(
                        accept_task,
                        return_exceptions=True,
                    )
                    break

                client_socket, client_address = accept_task.result()

                print(
                    f"[SERVER] Accepted client connection: {client_address}",
                    flush=True,
                )

                task = self._loop.create_task(
                    handle_connection(client_socket),
                )
                connection_tasks.add(task)
                task.add_done_callback(connection_tasks.discard)

        finally:
            print(
                "[SERVER] Starting graceful shutdown.",
                flush=True,
            )
            print(
                f"[SERVER] Active connection handlers: {len(connection_tasks)}",
                flush=True,
            )

            for task in connection_tasks:
                task.cancel()

            await asyncio.gather(
                *connection_tasks,
                return_exceptions=True,
            )

            print(
                "[SERVER] All connection handlers stopped.",
                flush=True,
            )

            shutdown_task.cancel()
            await asyncio.gather(
                shutdown_task,
                return_exceptions=True,
            )

            print(
                "[SERVER] IPC server stopped.",
                flush=True,
            )
