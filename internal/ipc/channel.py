from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Self


class IPChannel:
    def __init__(self, socket_path: Path) -> None:
        self._socket_path = socket_path
        self._reader: asyncio.StreamReader | None = None
        self._writer: asyncio.StreamWriter | None = None

    async def __aenter__(self) -> Self:
        self._reader, self._writer = await asyncio.open_unix_connection(str(self._socket_path))
        return self

    async def __aexit__(self, exc_type, exc_value, traceback) -> None:
        await self.close()

    async def send(self, message: dict) -> None:
        if self._writer is None:
            raise RuntimeError("Channel is not connected")

        data = json.dumps(message, ensure_ascii=False).encode("utf-8") + b"\n"

        self._writer.write(data)
        await self._writer.drain()

    async def receive(self) -> dict:
        if self._reader is None:
            raise RuntimeError("Channel is not connected")

        data = await self._reader.readline()

        if not data:
            raise ConnectionError("Server closed the connection")

        message = json.loads(data)

        if not isinstance(message, dict):
            raise ValueError("Server message must be a JSON object")

        return message

    async def close(self) -> None:
        if self._writer is None:
            return

        self._writer.close()
        await self._writer.wait_closed()

        self._reader = None
        self._writer = None
