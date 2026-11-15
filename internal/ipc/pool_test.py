from __future__ import annotations

import asyncio

import pytest

from internal.ipc.pool import IPCPool


class RecordingWriter:
    def __init__(self) -> None:
        self.errors: list[tuple[str, Exception]] = []

    async def accepted(self, request_id: str) -> None:
        pass

    async def event(self, request_id: str, data: dict) -> None:
        pass

    async def completed(self, request_id: str, data: dict) -> None:
        pass

    async def error(self, request_id: str, error: Exception) -> None:
        self.errors.append((request_id, error))


class RecordingWorker:
    def __init__(
        self,
        completed: list[str],
        started: asyncio.Queue[str] | None = None,
        release: asyncio.Event | None = None,
        active: dict | None = None,
    ) -> None:
        self.completed = completed
        self.started = started
        self.release = release
        self.active = active

    async def run(self, request: dict) -> None:
        request_id = request["request_id"]

        if self.active is not None:
            self.active["count"] += 1
            self.active["max"] = max(
                self.active["max"],
                self.active["count"],
            )

        if self.started is not None:
            await self.started.put(request_id)

        try:
            if self.release is not None:
                await self.release.wait()

            self.completed.append(request_id)
        finally:
            if self.active is not None:
                self.active["count"] -= 1


class FailingWorker:
    async def run(self, request: dict) -> None:
        raise ValueError("Worker failed")


class RecordingFactory:
    def __init__(
        self,
        completed: list[str] | None = None,
        started: asyncio.Queue[str] | None = None,
        release: asyncio.Event | None = None,
        active: dict | None = None,
    ) -> None:
        self.completed = completed if completed is not None else []
        self.started = started
        self.release = release
        self.active = active
        self.created = 0

    def create(self, writer: RecordingWriter) -> RecordingWorker:
        self.created += 1

        return RecordingWorker(
            completed=self.completed,
            started=self.started,
            release=self.release,
            active=self.active,
        )


class FailingFactory:
    def create(self, writer: RecordingWriter) -> FailingWorker:
        return FailingWorker()


class RaisingFactory:
    def create(self, writer: RecordingWriter) -> FailingWorker:
        raise ValueError("Factory failed")


@pytest.fixture
def request_data() -> dict:
    return {"request_id": "request-1"}


@pytest.mark.asyncio
async def test_rejects_zero_workers() -> None:
    with pytest.raises(
        ValueError,
        match="Worker pool size must be greater than zero",
    ):
        IPCPool(
            worker_factory=RecordingFactory(),
            size=0,
        )


@pytest.mark.asyncio
async def test_rejects_negative_worker_count() -> None:
    with pytest.raises(ValueError):
        IPCPool(
            worker_factory=RecordingFactory(),
            size=-1,
        )


@pytest.mark.asyncio
async def test_rejects_submit_before_start(
    request_data: dict,
) -> None:
    pool = IPCPool(
        worker_factory=RecordingFactory(),
        size=1,
    )

    with pytest.raises(
        RuntimeError,
        match="Worker pool is not accepting requests",
    ):
        await pool.submit(request_data, RecordingWriter())

    await pool.shutdown()


@pytest.mark.asyncio
async def test_start_is_idempotent(
    request_data: dict,
) -> None:
    factory = RecordingFactory()
    pool = IPCPool(
        worker_factory=factory,
        size=2,
    )

    await pool.start()
    await pool.start()

    writer = RecordingWriter()
    await pool.submit(request_data, writer)
    await pool.shutdown()

    assert factory.created == 1
    assert factory.completed == ["request-1"]


@pytest.mark.asyncio
async def test_processes_submitted_request(
    request_data: dict,
) -> None:
    factory = RecordingFactory()
    pool = IPCPool(
        worker_factory=factory,
        size=1,
    )

    await pool.start()
    await pool.submit(request_data, RecordingWriter())
    await pool.shutdown()

    assert factory.completed == ["request-1"]


@pytest.mark.asyncio
async def test_processes_all_queued_requests_in_order() -> None:
    factory = RecordingFactory()
    pool = IPCPool(
        worker_factory=factory,
        size=1,
    )

    await pool.start()

    for request_id in ("request-1", "request-2", "request-3"):
        await pool.submit(
            {"request_id": request_id},
            RecordingWriter(),
        )

    await pool.shutdown()

    assert factory.completed == [
        "request-1",
        "request-2",
        "request-3",
    ]


@pytest.mark.asyncio
async def test_shutdown_waits_for_running_worker() -> None:
    started = asyncio.Queue()
    release = asyncio.Event()
    factory = RecordingFactory(
        started=started,
        release=release,
    )
    pool = IPCPool(
        worker_factory=factory,
        size=1,
    )

    await pool.start()
    await pool.submit(
        {"request_id": "request-1"},
        RecordingWriter(),
    )

    assert await asyncio.wait_for(started.get(), timeout=1) == "request-1"

    shutdown_task = asyncio.create_task(pool.shutdown())

    await asyncio.sleep(0)

    assert not shutdown_task.done()

    release.set()
    await asyncio.wait_for(shutdown_task, timeout=1)

    assert factory.completed == ["request-1"]


@pytest.mark.asyncio
async def test_shutdown_processes_queued_requests() -> None:
    started = asyncio.Queue()
    release = asyncio.Event()
    factory = RecordingFactory(
        started=started,
        release=release,
    )
    pool = IPCPool(
        worker_factory=factory,
        size=1,
    )

    await pool.start()

    for request_id in ("request-1", "request-2", "request-3"):
        await pool.submit(
            {"request_id": request_id},
            RecordingWriter(),
        )

    assert await asyncio.wait_for(started.get(), timeout=1) == "request-1"

    shutdown_task = asyncio.create_task(pool.shutdown())

    await asyncio.sleep(0)
    assert not shutdown_task.done()

    release.set()
    await asyncio.wait_for(shutdown_task, timeout=1)

    assert factory.completed == [
        "request-1",
        "request-2",
        "request-3",
    ]


@pytest.mark.asyncio
async def test_shutdown_rejects_new_requests(
    request_data: dict,
) -> None:
    started = asyncio.Queue()
    release = asyncio.Event()
    pool = IPCPool(
        worker_factory=RecordingFactory(
            started=started,
            release=release,
        ),
        size=1,
    )

    await pool.start()
    await pool.submit(request_data, RecordingWriter())

    assert await asyncio.wait_for(started.get(), timeout=1) == "request-1"

    shutdown_task = asyncio.create_task(pool.shutdown())

    await asyncio.sleep(0)

    with pytest.raises(
        RuntimeError,
        match="Worker pool is not accepting requests",
    ):
        await pool.submit(
            {"request_id": "request-2"},
            RecordingWriter(),
        )

    release.set()
    await asyncio.wait_for(shutdown_task, timeout=1)


@pytest.mark.asyncio
async def test_repeated_shutdown_waits_for_completion() -> None:
    started = asyncio.Queue()
    release = asyncio.Event()
    pool = IPCPool(
        worker_factory=RecordingFactory(
            started=started,
            release=release,
        ),
        size=1,
    )

    await pool.start()
    await pool.submit(
        {"request_id": "request-1"},
        RecordingWriter(),
    )

    assert await asyncio.wait_for(started.get(), timeout=1) == "request-1"

    first_shutdown = asyncio.create_task(pool.shutdown())
    await asyncio.sleep(0)

    second_shutdown = asyncio.create_task(pool.shutdown())
    await asyncio.sleep(0)

    assert not first_shutdown.done()
    assert not second_shutdown.done()

    release.set()

    await asyncio.wait_for(
        asyncio.gather(first_shutdown, second_shutdown),
        timeout=1,
    )


@pytest.mark.asyncio
async def test_shutdown_before_start() -> None:
    pool = IPCPool(
        worker_factory=RecordingFactory(),
        size=1,
    )

    await pool.shutdown()

    with pytest.raises(
        RuntimeError,
        match="Worker pool is shutting down",
    ):
        await pool.start()


@pytest.mark.asyncio
async def test_repeated_shutdown_before_start() -> None:
    pool = IPCPool(
        worker_factory=RecordingFactory(),
        size=1,
    )

    await pool.shutdown()
    await pool.shutdown()


@pytest.mark.asyncio
async def test_worker_error_is_sent_to_writer(
    request_data: dict,
) -> None:
    writer = RecordingWriter()
    pool = IPCPool(
        worker_factory=FailingFactory(),
        size=1,
    )

    await pool.start()
    await pool.submit(request_data, writer)
    await pool.shutdown()

    assert len(writer.errors) == 1
    assert writer.errors[0][0] == "request-1"
    assert isinstance(writer.errors[0][1], ValueError)
    assert str(writer.errors[0][1]) == "Worker failed"


@pytest.mark.asyncio
async def test_factory_error_is_sent_to_writer(
    request_data: dict,
) -> None:
    writer = RecordingWriter()
    pool = IPCPool(
        worker_factory=RaisingFactory(),
        size=1,
    )

    await pool.start()
    await pool.submit(request_data, writer)
    await pool.shutdown()

    assert len(writer.errors) == 1
    assert writer.errors[0][0] == "request-1"
    assert isinstance(writer.errors[0][1], ValueError)
    assert str(writer.errors[0][1]) == "Factory failed"


@pytest.mark.asyncio
async def test_worker_pool_limits_concurrency() -> None:
    active = {
        "count": 0,
        "max": 0,
    }
    started = asyncio.Queue()
    release = asyncio.Event()

    factory = RecordingFactory(
        started=started,
        release=release,
        active=active,
    )
    pool = IPCPool(
        worker_factory=factory,
        size=2,
    )

    await pool.start()

    for index in range(4):
        await pool.submit(
            {"request_id": f"request-{index}"},
            RecordingWriter(),
        )

    first = await asyncio.wait_for(started.get(), timeout=1)
    second = await asyncio.wait_for(started.get(), timeout=1)

    assert [first, second] == ["request-0", "request-1"]
    assert active["max"] == 2

    release.set()
    await asyncio.wait_for(pool.shutdown(), timeout=1)

    remaining_started = [started.get_nowait() for _ in range(started.qsize())]

    assert remaining_started == ["request-2", "request-3"]
    assert sorted(factory.completed) == [
        "request-0",
        "request-1",
        "request-2",
        "request-3",
    ]
    assert len(factory.completed) == 4
    assert active["count"] == 0
    assert active["max"] == 2


@pytest.mark.asyncio
async def test_worker_error_does_not_stop_other_workers() -> None:
    class MixedFactory:
        def __init__(self) -> None:
            self.completed: list[str] = []

        def create(self, writer: RecordingWriter) -> object:
            if writer is failing_writer:
                return FailingWorker()

            return RecordingWorker(self.completed)

    failing_writer = RecordingWriter()
    successful_writer = RecordingWriter()
    factory = MixedFactory()
    pool = IPCPool(
        worker_factory=factory,
        size=1,
    )

    await pool.start()

    await pool.submit(
        {"request_id": "request-1"},
        failing_writer,
    )
    await pool.submit(
        {"request_id": "request-2"},
        successful_writer,
    )

    await pool.shutdown()

    assert len(failing_writer.errors) == 1
    assert factory.completed == ["request-2"]
