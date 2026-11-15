from __future__ import annotations

import asyncio
import json

from internal.models import MessageTypes


class IPCWriter:
    def __init__(
        self,
        writer: asyncio.StreamWriter,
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
