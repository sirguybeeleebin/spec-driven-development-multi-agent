from __future__ import annotations

import asyncio

import pytest

from internal.ipc.worker import IPCWorker, IPCWorkerFactory


class SampleCommand:
    def __init__(self, result: dict) -> None:
        self._result = result

    async def execute(self, args: dict) -> dict:
        return {
            **self._result,
            **args,
        }


class FailingCommand:
    async def execute(self, args: dict) -> dict:
        raise ValueError("Command failed")


class EventCommand:
    def __init__(
        self,
        queue: asyncio.Queue[dict],
        release: asyncio.Event,
    ) -> None:
        self._queue = queue
        self._release = release

    async def execute(self, args: dict) -> dict:
        self._queue.put_nowait({"message": "Command started"})
        await self._release.wait()
        return {"status": "success"}


class ImmediateEventCommand:
    def __init__(self, queue: asyncio.Queue[dict]) -> None:
        self._queue = queue

    async def execute(self, args: dict) -> dict:
        self._queue.put_nowait({"message": "Command finished"})
        return {"status": "success"}


class SampleRegistry:
    def __init__(
        self,
        command: object,
        args: dict | None = None,
    ) -> None:
        self.command = command
        self.args = args or {}
        self.request: dict | None = None
        self.queue: asyncio.Queue[dict] | None = None

    def create(
        self,
        request: dict,
        queue: asyncio.Queue[dict],
    ) -> tuple[object, dict]:
        self.request = request
        self.queue = queue
        return self.command, self.args


class FailingRegistry:
    def create(
        self,
        request: dict,
        queue: asyncio.Queue[dict],
    ) -> tuple[object, dict]:
        raise ValueError("Registry failed")


class RecordingWriter:
    def __init__(self) -> None:
        self.messages: list[dict] = []
        self.event_received = asyncio.Event()

    async def accepted(self, request_id: str) -> None:
        self.messages.append(
            {
                "type": "accepted",
                "request_id": request_id,
            }
        )

    async def event(self, request_id: str, data: dict) -> None:
        self.messages.append(
            {
                "type": "event",
                "request_id": request_id,
                "data": data,
            }
        )
        self.event_received.set()

    async def completed(self, request_id: str, data: dict) -> None:
        self.messages.append(
            {
                "type": "completed",
                "request_id": request_id,
                "data": data,
            }
        )

    async def error(self, request_id: str, error: Exception) -> None:
        self.messages.append(
            {
                "type": "error",
                "request_id": request_id,
                "error": str(error),
            }
        )


@pytest.fixture
def request_data() -> dict:
    return {
        "request_id": "request-1",
        "actor": "task",
        "action": "run",
        "args": {"task_id": "001"},
    }


@pytest.mark.asyncio
async def test_runs_command_and_sends_completed_response(
    request_data: dict,
) -> None:
    command = SampleCommand({"status": "success"})
    registry = SampleRegistry(
        command=command,
        args={"task_id": "001"},
    )
    writer = RecordingWriter()
    worker = IPCWorker(registry, writer)

    await worker.run(request_data)

    assert writer.messages == [
        {
            "type": "accepted",
            "request_id": "request-1",
        },
        {
            "type": "completed",
            "request_id": "request-1",
            "data": {
                "status": "success",
                "task_id": "001",
            },
        },
    ]


@pytest.mark.asyncio
async def test_passes_request_and_queue_to_registry(
    request_data: dict,
) -> None:
    registry = SampleRegistry(
        command=SampleCommand({"status": "success"}),
        args={"task_id": "001"},
    )
    writer = RecordingWriter()
    worker = IPCWorker(registry, writer)

    await worker.run(request_data)

    assert registry.request is request_data
    assert isinstance(registry.queue, asyncio.Queue)


@pytest.mark.asyncio
async def test_sends_events_while_command_is_running(
    request_data: dict,
) -> None:
    release = asyncio.Event()
    writer = RecordingWriter()

    class EventRegistry:
        def create(
            self,
            request: dict,
            queue: asyncio.Queue[dict],
        ) -> tuple[EventCommand, dict]:
            return EventCommand(queue, release), {}

    worker = IPCWorker(EventRegistry(), writer)

    worker_task = asyncio.create_task(worker.run(request_data))

    await asyncio.wait_for(writer.event_received.wait(), timeout=1)
    release.set()

    await worker_task

    assert writer.messages == [
        {
            "type": "accepted",
            "request_id": "request-1",
        },
        {
            "type": "event",
            "request_id": "request-1",
            "data": {"message": "Command started"},
        },
        {
            "type": "completed",
            "request_id": "request-1",
            "data": {"status": "success"},
        },
    ]


@pytest.mark.asyncio
async def test_sends_pending_events_after_command_finishes(
    request_data: dict,
) -> None:
    class EventRegistry:
        def create(
            self,
            request: dict,
            queue: asyncio.Queue[dict],
        ) -> tuple[ImmediateEventCommand, dict]:
            return ImmediateEventCommand(queue), {}

    writer = RecordingWriter()
    worker = IPCWorker(EventRegistry(), writer)

    await worker.run(request_data)

    assert writer.messages == [
        {
            "type": "accepted",
            "request_id": "request-1",
        },
        {
            "type": "event",
            "request_id": "request-1",
            "data": {"message": "Command finished"},
        },
        {
            "type": "completed",
            "request_id": "request-1",
            "data": {"status": "success"},
        },
    ]


@pytest.mark.asyncio
async def test_sends_error_when_registry_fails(
    request_data: dict,
) -> None:
    writer = RecordingWriter()
    worker = IPCWorker(FailingRegistry(), writer)

    await worker.run(request_data)

    assert writer.messages == [
        {
            "type": "error",
            "request_id": "request-1",
            "error": "Registry failed",
        },
    ]


@pytest.mark.asyncio
async def test_sends_error_when_command_fails(
    request_data: dict,
) -> None:
    registry = SampleRegistry(
        command=FailingCommand(),
    )
    writer = RecordingWriter()
    worker = IPCWorker(registry, writer)

    await worker.run(request_data)

    assert writer.messages == [
        {
            "type": "accepted",
            "request_id": "request-1",
        },
        {
            "type": "error",
            "request_id": "request-1",
            "error": "Command failed",
        },
    ]


@pytest.mark.asyncio
async def test_uses_request_id_for_all_messages(
    request_data: dict,
) -> None:
    request_data["request_id"] = "custom-request-id"

    registry = SampleRegistry(
        command=SampleCommand({"status": "success"}),
    )
    writer = RecordingWriter()
    worker = IPCWorker(registry, writer)

    await worker.run(request_data)

    assert all(message["request_id"] == "custom-request-id" for message in writer.messages)


def test_factory_creates_worker_with_registry() -> None:
    registry = SampleRegistry(
        command=SampleCommand({"status": "success"}),
    )
    factory = IPCWorkerFactory(registry)
    writer = RecordingWriter()

    worker = factory.create(writer)

    assert isinstance(worker, IPCWorker)
    assert worker._registry is registry
    assert worker._writer is writer
