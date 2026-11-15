from __future__ import annotations

import asyncio
import json
import socket
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any, Self


class IPCChannel:
    def __init__(
        self,
        loop: asyncio.AbstractEventLoop,
        socket_path: Path,
    ) -> None:
        self._loop = loop
        self._socket_path = socket_path
        self._socket: socket.socket | None = None
        self._buffer = bytearray()
        self._queues: dict[
            str,
            asyncio.Queue[dict],
        ] = {}
        self._reader_task: asyncio.Task[None] | None = None

    async def __aenter__(self) -> Self:
        self._buffer.clear()
        self._queues.clear()

        connection = socket.socket(
            socket.AF_UNIX,
            socket.SOCK_STREAM,
        )
        connection.setblocking(False)
        self._socket = connection

        await self._loop.sock_connect(
            connection,
            str(self._socket_path),
        )

        async def read_messages() -> None:
            while True:
                data = await self._loop.sock_recv(
                    connection,
                    65536,
                )

                if not data:
                    return

                self._buffer.extend(data)

                while b"\n" in self._buffer:
                    line, _, remainder = self._buffer.partition(b"\n")
                    self._buffer = bytearray(remainder)

                    if not line:
                        continue

                    message = json.loads(line)
                    message_request_id = message["request_id"]

                    queue = self._queues.setdefault(
                        message_request_id,
                        asyncio.Queue(),
                    )
                    queue.put_nowait(message)

        self._reader_task = self._loop.create_task(read_messages())

        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: object | None,
    ) -> None:
        reader_task = self._reader_task
        self._reader_task = None

        try:
            if reader_task is not None:
                reader_task.cancel()

                try:
                    await reader_task
                except asyncio.CancelledError:
                    pass
        finally:
            if self._socket is not None:
                self._socket.close()
                self._socket = None

            self._queues.clear()
            self._buffer.clear()

    async def send(
        self,
        request_id: str,
        payload: dict[str, Any],
    ) -> None:
        self._queues.setdefault(
            request_id,
            asyncio.Queue(),
        )

        data = (
            json.dumps(
                payload,
                ensure_ascii=False,
            ).encode("utf-8")
            + b"\n"
        )

        await self._loop.sock_sendall(
            self._socket,
            data,
        )

    async def recv(
        self,
        request_id: str,
    ) -> AsyncIterator[dict]:
        queue = self._queues.setdefault(
            request_id,
            asyncio.Queue(),
        )

        while True:
            message = await queue.get()
            yield message
