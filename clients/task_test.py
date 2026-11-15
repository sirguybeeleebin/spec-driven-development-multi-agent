from collections.abc import AsyncIterator

import pytest

from clients.task import TaskAddClient, TaskRunClient
from models import Actors, TaskActions


class StubIPCClient:
    def __init__(self, messages: list[dict]) -> None:
        self.messages = messages
        self.request_id: str | None = None
        self.actor: Actors | None = None
        self.action: TaskActions | None = None
        self.args: dict | None = None

    async def execute(
        self,
        request_id: str,
        actor: Actors,
        action: TaskActions,
        args: dict,
    ) -> AsyncIterator[dict]:
        self.request_id = request_id
        self.actor = actor
        self.action = action
        self.args = args

        for message in self.messages:
            yield message


@pytest.mark.asyncio
async def test_task_add_forwards_messages() -> None:
    expected = [
        {"type": "event", "content": "Adding task"},
        {"type": "response", "task_id": "task-1"},
    ]
    ipc = StubIPCClient(expected)

    client = TaskAddClient(ipc)

    messages = [message async for message in client.execute("specification-1")]

    assert messages == expected
    assert messages[0] is expected[0]
    assert messages[1] is expected[1]


@pytest.mark.asyncio
async def test_task_add_passes_correct_request() -> None:
    ipc = StubIPCClient([])

    client = TaskAddClient(ipc)

    messages = [message async for message in client.execute("specification-1")]

    assert messages == []
    assert ipc.actor is Actors.TASK
    assert ipc.action is TaskActions.ADD
    assert ipc.args == {"specification_id": "specification-1"}
    assert ipc.request_id is not None
    assert len(ipc.request_id) == 36


@pytest.mark.asyncio
async def test_task_add_preserves_event_and_error_order() -> None:
    expected = [
        {"type": "event", "content": "Adding task"},
        {"type": "error", "error": "Task creation failed"},
    ]
    ipc = StubIPCClient(expected)

    client = TaskAddClient(ipc)

    messages = [message async for message in client.execute("specification-1")]

    assert messages == expected
    assert messages[0] is expected[0]
    assert messages[1] is expected[1]


@pytest.mark.asyncio
async def test_task_run_forwards_messages() -> None:
    expected = [
        {"type": "event", "content": "Running task"},
        {"type": "response", "status": "completed"},
    ]
    ipc = StubIPCClient(expected)

    client = TaskRunClient(ipc)

    messages = [message async for message in client.execute("task-1")]

    assert messages == expected
    assert messages[0] is expected[0]
    assert messages[1] is expected[1]


@pytest.mark.asyncio
async def test_task_run_passes_correct_request() -> None:
    ipc = StubIPCClient([])

    client = TaskRunClient(ipc)

    messages = [message async for message in client.execute("task-1")]

    assert messages == []
    assert ipc.actor is Actors.TASK
    assert ipc.action is TaskActions.RUN
    assert ipc.args == {"task_id": "task-1"}
    assert ipc.request_id is not None
    assert len(ipc.request_id) == 36


@pytest.mark.asyncio
async def test_task_run_preserves_event_and_error_order() -> None:
    expected = [
        {"type": "event", "content": "Running task"},
        {"type": "error", "error": "Task execution failed"},
    ]
    ipc = StubIPCClient(expected)

    client = TaskRunClient(ipc)

    messages = [message async for message in client.execute("task-1")]

    assert messages == expected
    assert messages[0] is expected[0]
    assert messages[1] is expected[1]
