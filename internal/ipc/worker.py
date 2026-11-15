from __future__ import annotations

import asyncio
from typing import Protocol


class Command(Protocol):
    async def execute(self, args: dict) -> dict: ...


class IPCRegistry(Protocol):
    def create(
        self,
        request: dict,
        queue: asyncio.Queue[dict],
    ) -> tuple[Command, dict]: ...


class IPCWriter(Protocol):
    async def accepted(self, request_id: str) -> None: ...
    async def event(self, request_id: str, data: dict) -> None: ...
    async def completed(self, request_id: str, data: dict) -> None: ...
    async def error(self, request_id: str, error: Exception) -> None: ...


class IPCWorker:
    def __init__(
        self,
        registry: IPCRegistry,
        writer: IPCWriter,
    ) -> None:
        self._registry = registry
        self._writer = writer
        self._queue: asyncio.Queue[dict] = asyncio.Queue()

    async def run(self, request: dict) -> None:
        request_id = request["request_id"]

        try:
            command, args = self._registry.create(request, self._queue)
        except Exception as error:
            await self._writer.error(request_id, error)
            return

        await self._writer.accepted(request_id)

        command_task = asyncio.create_task(command.execute(args))

        try:
            while not command_task.done():
                event_task = asyncio.create_task(self._queue.get())

                done, _ = await asyncio.wait(
                    {command_task, event_task},
                    return_when=asyncio.FIRST_COMPLETED,
                )

                if event_task in done:
                    await self._writer.event(
                        request_id,
                        event_task.result(),
                    )
                else:
                    event_task.cancel()
                    await asyncio.gather(
                        event_task,
                        return_exceptions=True,
                    )

            while not self._queue.empty():
                await self._writer.event(
                    request_id,
                    self._queue.get_nowait(),
                )

            result = command_task.result()

        except Exception as error:
            if not command_task.done():
                command_task.cancel()
                await asyncio.gather(
                    command_task,
                    return_exceptions=True,
                )

            await self._writer.error(request_id, error)
            return

        finally:
            if not command_task.done():
                command_task.cancel()
                await asyncio.gather(
                    command_task,
                    return_exceptions=True,
                )

        await self._writer.completed(request_id, result)


class IPCWorkerFactory:
    def __init__(self, registry: IPCRegistry) -> None:
        self._registry = registry

    def create(self, writer: IPCWriter) -> IPCWorker:
        return IPCWorker(
            registry=self._registry,
            writer=writer,
        )
