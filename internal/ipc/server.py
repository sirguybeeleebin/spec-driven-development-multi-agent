from __future__ import annotations

import asyncio
import json
import socket
import traceback
from asyncio import StreamReader, StreamWriter
from time import perf_counter
from typing import Protocol

from internal.models import Actions, Actors, TaskResponseTypes


class Command(Protocol):
    async def execute(self, inputs: dict) -> dict: ...


class Router(Protocol):
    def route(
        self,
        data: dict,
        writer: StreamWriter,
    ) -> tuple[Command, dict]: ...


class IPCServer:
    def __init__(
        self,
        *,
        router: Router,
        semaphore: asyncio.Semaphore,
        command_socket: socket.socket,
        shutdown_event: asyncio.Event,
    ) -> None:
        self._router = router
        self._semaphore = semaphore
        self._command_socket = command_socket
        self._shutdown_event = shutdown_event

    async def run(self) -> None:
        connection_tasks: set[asyncio.Task[None]] = set()
        active_operations: dict[
            tuple[str, str],
            asyncio.Task[dict],
        ] = {}

        started_at = perf_counter()

        print("[IPC SERVER] Starting", flush=True)
        print(
            f"[IPC SERVER] Socket: {self._command_socket.getsockname()}",
            flush=True,
        )
        print(
            f"[IPC SERVER] Max pool size: {self._semaphore._value}",
            flush=True,
        )

        async def handle_connection(
            reader: StreamReader,
            writer: StreamWriter,
        ) -> None:
            connection_task = asyncio.current_task()
            assert connection_task is not None

            connection_tasks.add(connection_task)

            peer = writer.get_extra_info("peername")

            print(
                f"\n[IPC SERVER] Client connected: {peer}",
                flush=True,
            )
            print(
                f"[IPC SERVER] Active connections: {len(connection_tasks)}",
                flush=True,
            )

            request_number = 0

            try:
                while not self._shutdown_event.is_set():
                    try:
                        line = await asyncio.wait_for(
                            reader.readline(),
                            timeout=0.5,
                        )
                    except TimeoutError:
                        continue

                    if not line:
                        print(
                            f"[IPC SERVER] Client disconnected: {peer}",
                            flush=True,
                        )
                        break

                    request_number += 1
                    request_started_at = perf_counter()

                    print(
                        f"\n[IPC SERVER] Request #{request_number} received",
                        flush=True,
                    )
                    print(
                        f"[IPC SERVER] Raw request: {line.decode(errors='replace').rstrip()}",
                        flush=True,
                    )

                    try:
                        request = json.loads(line)

                        print(
                            f"[IPC SERVER] Request parsed: {request}",
                            flush=True,
                        )

                        command, inputs = self._router.route(
                            request,
                            writer,
                        )

                        actor = request["actor"]
                        action = request["action"]

                        print(
                            f"[IPC SERVER] Command selected: {type(command).__name__}",
                            flush=True,
                        )
                        print(
                            f"[IPC SERVER] Inputs created: {inputs}",
                            flush=True,
                        )

                        if action == Actions.CANCEL:
                            execution_id = inputs["execution_id"]
                            operation_key = (actor, execution_id)

                            operation = active_operations.get(operation_key)

                            if operation is not None and not operation.done():
                                print(
                                    f"[IPC SERVER] Cancelling operation: {operation_key}",
                                    flush=True,
                                )

                                operation.cancel()

                                await asyncio.gather(
                                    operation,
                                    return_exceptions=True,
                                )

                                print(
                                    f"[IPC SERVER] Operation cancelled: {operation_key}",
                                    flush=True,
                                )
                            else:
                                print(
                                    f"[IPC SERVER] No active operation found: {operation_key}",
                                    flush=True,
                                )

                            result = await command.execute(inputs)

                        elif action == Actions.RUN and actor in (Actors.TASK, Actors.WORKFLOW):
                            execution_id = inputs["execution_id"]
                            operation_key = (actor, execution_id)

                            if operation_key in active_operations:
                                raise ValueError(f"Operation is already running: {operation_key}")

                            semaphore_started_at = perf_counter()

                            print(
                                "[IPC SERVER] Waiting for semaphore...",
                                flush=True,
                            )

                            async with self._semaphore:
                                print(
                                    f"[IPC SERVER] Semaphore acquired after "
                                    f"{perf_counter() - semaphore_started_at:.3f}s",
                                    flush=True,
                                )

                                operation = asyncio.create_task(
                                    command.execute(inputs),
                                )

                                active_operations[operation_key] = operation

                                print(
                                    f"[IPC SERVER] Operation started: {operation_key}",
                                    flush=True,
                                )

                                try:
                                    result = await operation

                                except asyncio.CancelledError:
                                    if not operation.cancelled():
                                        raise

                                    result = {
                                        "status": "cancelled",
                                        "execution_id": execution_id,
                                    }

                                finally:
                                    active_operations.pop(
                                        operation_key,
                                        None,
                                    )

                                print(
                                    f"[IPC SERVER] Operation completed: {operation_key}",
                                    flush=True,
                                )

                        else:
                            semaphore_started_at = perf_counter()

                            print(
                                "[IPC SERVER] Waiting for semaphore...",
                                flush=True,
                            )

                            async with self._semaphore:
                                print(
                                    f"[IPC SERVER] Semaphore acquired after "
                                    f"{perf_counter() - semaphore_started_at:.3f}s",
                                    flush=True,
                                )

                                result = await command.execute(inputs)

                        response = {
                            "type": TaskResponseTypes.RESULT,
                            "data": result,
                        }

                    except Exception as error:
                        print(
                            f"\n[IPC SERVER] Request failed: {type(error).__name__}: {error}",
                            flush=True,
                        )
                        traceback.print_exc()

                        response = {
                            "type": TaskResponseTypes.ERROR,
                            "error": str(error),
                            "error_type": type(error).__name__,
                        }

                    print(
                        f"[IPC SERVER] Sending response: {response}",
                        flush=True,
                    )

                    writer.write(
                        json.dumps(
                            response,
                            ensure_ascii=False,
                        ).encode()
                        + b"\n"
                    )

                    await writer.drain()

                    print(
                        f"[IPC SERVER] Response sent in {perf_counter() - request_started_at:.3f}s",
                        flush=True,
                    )

            except asyncio.CancelledError:
                print(
                    f"[IPC SERVER] Connection task cancelled: {peer}",
                    flush=True,
                )
                raise

            except Exception:
                print(
                    f"[IPC SERVER] Connection error: {peer}",
                    flush=True,
                )
                traceback.print_exc()

            finally:
                print(
                    f"[IPC SERVER] Closing connection: {peer}",
                    flush=True,
                )

                writer.close()

                try:
                    await writer.wait_closed()
                except Exception:
                    traceback.print_exc()

                connection_tasks.discard(connection_task)

                print(
                    f"[IPC SERVER] Connection closed: {peer}",
                    flush=True,
                )
                print(
                    f"[IPC SERVER] Active connections: {len(connection_tasks)}",
                    flush=True,
                )

        server = await asyncio.start_unix_server(
            handle_connection,
            sock=self._command_socket,
        )

        print("[IPC SERVER] Listening", flush=True)

        try:
            await self._shutdown_event.wait()

        finally:
            print(
                "\n[IPC SERVER] Shutdown signal received",
                flush=True,
            )

            print("[IPC SERVER] Closing listener...", flush=True)
            server.close()

            operations = list(active_operations.values())

            print(
                f"[IPC SERVER] Cancelling {len(operations)} active operations",
                flush=True,
            )

            for operation in operations:
                operation.cancel()

            if operations:
                await asyncio.gather(
                    *operations,
                    return_exceptions=True,
                )

            print(
                f"[IPC SERVER] Waiting for {len(connection_tasks)} active connections",
                flush=True,
            )

            if connection_tasks:
                await asyncio.gather(
                    *connection_tasks,
                    return_exceptions=True,
                )

            await server.wait_closed()

            print(
                "[IPC SERVER] Listener closed",
                flush=True,
            )
            print(
                f"[IPC SERVER] Stopped in {perf_counter() - started_at:.3f}s",
                flush=True,
            )
