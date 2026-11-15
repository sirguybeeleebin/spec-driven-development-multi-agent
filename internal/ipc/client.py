from __future__ import annotations

import asyncio
import json
from asyncio import StreamReader, StreamWriter
from pathlib import Path


class IPCClient:
    def __init__(self, socket_path: str | Path) -> None:
        self._socket_path = str(socket_path)
        self._reader: StreamReader | None = None
        self._writer: StreamWriter | None = None

    async def __aenter__(self) -> IPCClient:
        print(
            f"[IPC Client] Connecting to: {self._socket_path}",
            flush=True,
        )

        self._reader, self._writer = await asyncio.open_unix_connection(
            self._socket_path,
        )

        print("[IPC Client] Connected", flush=True)
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback,
    ) -> None:
        if self._writer is None:
            return

        print("[IPC Client] Closing connection", flush=True)

        self._writer.close()
        await self._writer.wait_closed()

        print("[IPC Client] Connection closed", flush=True)

    async def send(self, message: dict) -> None:
        if self._writer is None:
            raise RuntimeError("IPCClient is not connected.")

        serialized_message = json.dumps(
            message,
            ensure_ascii=False,
        )

        print(
            f"[IPC Client] Sending: {serialized_message}",
            flush=True,
        )

        self._writer.write(serialized_message.encode() + b"\n")
        await self._writer.drain()

        print("[IPC Client] Message sent", flush=True)

    async def receive(self) -> dict:
        if self._reader is None:
            raise RuntimeError("IPCClient is not connected.")

        line = await self._reader.readline()

        if not line:
            print(
                "[IPC Client] Server closed the connection",
                flush=True,
            )
            raise ConnectionError("Server closed the connection.")

        raw_message = line.decode(errors="replace").rstrip()

        print(
            f"[IPC Client] Received: {raw_message}",
            flush=True,
        )

        response = json.loads(raw_message)

        print(
            f"[IPC Client] Parsed response: {response}",
            flush=True,
        )

        return response
