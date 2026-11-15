from __future__ import annotations

import asyncio
from typing import Protocol


class IPCWriter(Protocol):
    async def accepted(self, request_id: str) -> None: ...

    async def event(self, request_id: str, data: dict) -> None: ...

    async def completed(self, request_id: str, data: dict) -> None: ...

    async def error(self, request_id: str, error: Exception) -> None: ...


class IPCWorker(Protocol):
    async def run(self, request: dict) -> None: ...


class IPCWorkerFactory(Protocol):
    def create(self, writer: IPCWriter) -> IPCWorker: ...


class IPCPool:
    def __init__(
        self,
        worker_factory: IPCWorkerFactory,
        size: int,
    ) -> None:
        if size < 1:
            raise ValueError("Worker pool size must be greater than zero")

        self._worker_factory = worker_factory
        self._size = size
        self._queue: asyncio.Queue[tuple[dict, IPCWriter] | None] = asyncio.Queue()
        self._tasks: list[asyncio.Task[None]] = []
        self._lock = asyncio.Lock()
        self._stopped = asyncio.Event()
        self._started = False
        self._closing = False

    async def start(self) -> None:
        async with self._lock:
            if self._started:
                return

            if self._closing:
                raise RuntimeError("Worker pool is shutting down")

            self._started = True

            async def run_worker() -> None:
                while True:
                    item = await self._queue.get()

                    if item is None:
                        return

                    request, writer = item

                    try:
                        worker = self._worker_factory.create(writer)
                        await worker.run(request)
                    except Exception as error:
                        try:
                            await writer.error(request["request_id"], error)
                        except Exception:
                            pass

            self._tasks = [asyncio.create_task(run_worker()) for _ in range(self._size)]

    async def submit(
        self,
        request: dict,
        writer: IPCWriter,
    ) -> None:
        async with self._lock:
            if not self._started or self._closing:
                raise RuntimeError("Worker pool is not accepting requests")

            await self._queue.put((request, writer))

    async def shutdown(self) -> None:
        async with self._lock:
            if not self._started:
                self._closing = True
                self._stopped.set()
                return

            if self._closing:
                wait_for_shutdown = True
            else:
                self._closing = True
                wait_for_shutdown = False

                for _ in range(self._size):
                    await self._queue.put(None)

        if wait_for_shutdown:
            await self._stopped.wait()
            return

        try:
            await asyncio.gather(*self._tasks)
        finally:
            self._stopped.set()
