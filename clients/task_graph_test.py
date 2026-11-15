from collections.abc import AsyncIterator

import pytest

from clients.task_graph import TaskGraphRunClient
from models import Actors, TaskGraphActions


class StubIPCClient:
    def __init__(self, messages: list[dict]) -> None:
        self.messages = messages
        self.request_id: str | None = None
        self.actor: Actors | None = None
        self.action: TaskGraphActions | None = None
        self.args: dict | None = None

    async def execute(
        self,
        request_id: str,
        actor: Actors,
        action: TaskGraphActions,
        args: dict,
    ) -> AsyncIterator[dict]:
        self.request_id = request_id
        self.actor = actor
        self.action = action
        self.args = args

        for message in self.messages:
            yield message


@pytest.mark.asyncio
async def test_workflow_run_forwards_messages() -> None:
    expected = [
        {"type": "event", "content": "Running workflow"},
        {"type": "response", "status": "completed"},
    ]
    ipc = StubIPCClient(expected)

    client = TaskGraphRunClient(ipc)

    messages = [message async for message in client.execute("workflow-1")]

    assert messages == expected
    assert messages[0] is expected[0]
    assert messages[1] is expected[1]


@pytest.mark.asyncio
async def test_workflow_run_passes_correct_request() -> None:
    ipc = StubIPCClient([])

    client = TaskGraphRunClient(ipc)

    messages = [message async for message in client.execute("workflow-1")]

    assert messages == []
    assert ipc.actor is Actors.WORKFLOW
    assert ipc.action is TaskGraphActions.RUN
    assert ipc.args == {"workflow_id": "workflow-1"}
    assert ipc.request_id is not None
    assert len(ipc.request_id) == 36


@pytest.mark.asyncio
async def test_workflow_run_preserves_event_and_error_order() -> None:
    expected = [
        {"type": "event", "content": "Running workflow"},
        {"type": "error", "error": "Workflow execution failed"},
    ]
    ipc = StubIPCClient(expected)

    client = TaskGraphRunClient(ipc)

    messages = [message async for message in client.execute("workflow-1")]

    assert messages == expected
    assert messages[0] is expected[0]
    assert messages[1] is expected[1]
