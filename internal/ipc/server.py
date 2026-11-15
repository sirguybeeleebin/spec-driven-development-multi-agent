from __future__ import annotations

import asyncio
import json
import socket
from typing import Protocol

from internal.models import MessageTypes


class StreamReader(Protocol):
    async def readline(self) -> bytes: ...


class StreamWriter(Protocol):
    def write(self, data: bytes) -> None: ...
    async def drain(self) -> None: ...
    def close(self) -> None: ...
    async def wait_closed(self) -> None: ...


class IPCWriter(Protocol):
    async def accepted(self, request_id: str) -> None: ...
    async def event(self, request_id: str, data: dict) -> None: ...
    async def completed(self, request_id: str, data: dict) -> None: ...
    async def error(self, request_id: str, error: Exception) -> None: ...


class IPCPool(Protocol):
    async def start(self) -> None: ...
    async def submit(self, request: dict, writer: IPCWriter) -> None: ...
    async def shutdown(self) -> None: ...


class IPCStreamWriter:
    def __init__(
        self,
        writer: StreamWriter,
        lock: asyncio.Lock,
    ) -> None:
        self._writer = writer
        self._lock = lock

    async def accepted(self, request_id: str) -> None:
        message = {
            "type": MessageTypes.RESPONSE,
            "request_id": request_id,
            "status": "accepted",
        }
        data = json.dumps(message).encode() + b"\n"

        async with self._lock:
            self._writer.write(data)
            await self._writer.drain()

    async def event(self, request_id: str, data: dict) -> None:
        message = {
            "type": MessageTypes.EVENT,
            "request_id": request_id,
            "data": data,
        }
        encoded = json.dumps(message).encode() + b"\n"

        async with self._lock:
            self._writer.write(encoded)
            await self._writer.drain()

    async def completed(self, request_id: str, data: dict) -> None:
        message = {
            "type": MessageTypes.RESPONSE,
            "request_id": request_id,
            "status": "completed",
            "data": data,
        }
        encoded = json.dumps(message).encode() + b"\n"

        async with self._lock:
            self._writer.write(encoded)
            await self._writer.drain()

    async def error(self, request_id: str, error: Exception) -> None:
        message = {
            "type": MessageTypes.ERROR,
            "request_id": request_id,
            "error": str(error),
        }
        encoded = json.dumps(message).encode() + b"\n"

        async with self._lock:
            self._writer.write(encoded)
            await self._writer.drain()


class IPCServer:
    def __init__(
        self,
        server_socket: socket.socket,
        worker_pool: IPCPool,
        shutdown_event: asyncio.Event,
    ) -> None:
        self._server_socket = server_socket
        self._worker_pool = worker_pool
        self._shutdown_event = shutdown_event

    async def run(self) -> None:
        loop = asyncio.get_running_loop()
        connection_tasks: set[asyncio.Task[None]] = set()
        client_writers: set[StreamWriter] = set()

        shutdown_task = asyncio.create_task(self._shutdown_event.wait())

        async def handle_connection(
            client_socket: socket.socket,
        ) -> None:
            writer: StreamWriter | None = None

            try:
                reader, writer = await asyncio.open_connection(
                    sock=client_socket,
                )
                client_writers.add(writer)
                write_lock = asyncio.Lock()

                while not self._shutdown_event.is_set():
                    read_task = asyncio.create_task(reader.readline())

                    done, _ = await asyncio.wait(
                        {read_task, shutdown_task},
                        return_when=asyncio.FIRST_COMPLETED,
                    )

                    if shutdown_task in done:
                        read_task.cancel()
                        await asyncio.gather(
                            read_task,
                            return_exceptions=True,
                        )
                        return

                    line = read_task.result()

                    if not line:
                        return

                    await self._worker_pool.submit(
                        json.loads(line),
                        IPCStreamWriter(writer, write_lock),
                    )

            except (ConnectionError, OSError, json.JSONDecodeError):
                return

            finally:
                if writer is None:
                    client_socket.close()
                else:
                    client_writers.discard(writer)
                    writer.close()
                    await writer.wait_closed()

        try:
            await self._worker_pool.start()

            while not self._shutdown_event.is_set():
                accept_task = asyncio.create_task(loop.sock_accept(self._server_socket))

                done, _ = await asyncio.wait(
                    {accept_task, shutdown_task},
                    return_when=asyncio.FIRST_COMPLETED,
                )

                if shutdown_task in done:
                    if accept_task.done() and not accept_task.cancelled():
                        client_socket, _ = accept_task.result()
                        client_socket.close()
                    else:
                        accept_task.cancel()
                        await asyncio.gather(
                            accept_task,
                            return_exceptions=True,
                        )
                    break

                client_socket, _ = accept_task.result()
                task = asyncio.create_task(handle_connection(client_socket))
                connection_tasks.add(task)
                task.add_done_callback(connection_tasks.discard)

        finally:
            self._server_socket.close()

            await asyncio.gather(
                *connection_tasks,
                return_exceptions=True,
            )

            await self._worker_pool.shutdown()

            for writer in client_writers:
                writer.close()

            await asyncio.gather(
                *(writer.wait_closed() for writer in client_writers),
                return_exceptions=True,
            )

            shutdown_task.cancel()
            await asyncio.gather(
                shutdown_task,
                return_exceptions=True,
            )
