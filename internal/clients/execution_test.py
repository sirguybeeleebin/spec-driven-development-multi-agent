from __future__ import annotations

from collections.abc import AsyncIterator

import pytest

from internal.clients.execution import (
    ExecutionCancelClient,
    ExecutionListClient,
)
from internal.models import Actors, ExecutionActions


class StubIPCClient:
    def __init__(self, messages: list[dict]) -> None:
        self.messages = messages
        self.calls: list[dict] = []

    async def execute(self, **kwargs) -> AsyncIterator[dict]:
        self.calls.append(kwargs)

        for message in self.messages:
            yield message


@pytest.mark.asyncio
async def test_execution_cancel_client_sends_cancel_request():
    messages = [
        {"type": "accepted"},
        {"type": "completed"},
    ]
    ipc_client = StubIPCClient(messages)
    client = ExecutionCancelClient(ipc_client)

    result = [message async for message in client.execute("execution-1")]

    assert result == messages
    assert len(ipc_client.calls) == 1

    request = ipc_client.calls[0]

    assert request["actor"] == Actors.EXECUTION
    assert request["action"] == ExecutionActions.CANCEL
    assert request["args"] == {"execution_id": "execution-1"}
    assert isinstance(request["request_id"], str)
    assert request["request_id"]


@pytest.mark.asyncio
async def test_execution_list_client_sends_list_request():
    messages = [
        {"type": "accepted"},
        {"type": "completed", "executions": []},
    ]
    ipc_client = StubIPCClient(messages)
    client = ExecutionListClient(ipc_client)

    result = [message async for message in client.execute()]

    assert result == messages
    assert len(ipc_client.calls) == 1

    request = ipc_client.calls[0]

    assert request["actor"] == Actors.EXECUTION
    assert request["action"] == ExecutionActions.LIST
    assert request["args"] == {}
    assert isinstance(request["request_id"], str)
    assert request["request_id"]


@pytest.mark.asyncio
async def test_execution_cancel_client_generates_unique_request_ids():
    ipc_client = StubIPCClient([])
    client = ExecutionCancelClient(ipc_client)

    async for _ in client.execute("execution-1"):
        pass

    async for _ in client.execute("execution-2"):
        pass

    request_ids = [request["request_id"] for request in ipc_client.calls]

    assert len(request_ids) == 2
    assert len(set(request_ids)) == 2


@pytest.mark.asyncio
async def test_execution_list_client_generates_unique_request_ids():
    ipc_client = StubIPCClient([])
    client = ExecutionListClient(ipc_client)

    async for _ in client.execute():
        pass

    async for _ in client.execute():
        pass

    request_ids = [request["request_id"] for request in ipc_client.calls]

    assert len(request_ids) == 2
    assert len(set(request_ids)) == 2
