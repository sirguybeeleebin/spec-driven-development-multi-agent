from __future__ import annotations

from collections.abc import AsyncIterator

import pytest

from internal.clients.workflow import WorkflowRunClient
from internal.models import Actors, WorkflowActions


class StubIPCClient:
    def __init__(self, messages: list[dict]) -> None:
        self.messages = messages
        self.calls: list[dict] = []

    async def execute(self, **kwargs) -> AsyncIterator[dict]:
        self.calls.append(kwargs)

        for message in self.messages:
            yield message


@pytest.mark.asyncio
async def test_workflow_run_client_sends_run_request():
    messages = [
        {"type": "accepted"},
        {"type": "completed", "workflow_id": "workflow-1"},
    ]
    ipc_client = StubIPCClient(messages)
    client = WorkflowRunClient(ipc_client)

    result = [message async for message in client.execute("workflow-1")]

    assert result == messages
    assert len(ipc_client.calls) == 1

    request = ipc_client.calls[0]

    assert request["actor"] == Actors.WORKFLOW
    assert request["action"] == WorkflowActions.RUN
    assert request["args"] == {"workflow_id": "workflow-1"}
    assert isinstance(request["request_id"], str)
    assert request["request_id"]


@pytest.mark.asyncio
async def test_workflow_run_client_generates_unique_request_ids():
    ipc_client = StubIPCClient([])
    client = WorkflowRunClient(ipc_client)

    async for _ in client.execute("workflow-1"):
        pass

    async for _ in client.execute("workflow-2"):
        pass

    request_ids = [request["request_id"] for request in ipc_client.calls]

    assert len(request_ids) == 2
    assert len(set(request_ids)) == 2
