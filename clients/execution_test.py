from __future__ import annotations

from collections.abc import AsyncIterator

import pytest

from clients.execution import (
    ExecutionCancelClient,
    ExecutionListClient,
)
from models import Actors, ExecutionActions


class StubIPCClient:
    def __init__(self, messages: list[dict]) -> None:
        self.messages = messages
        self.request_id: str | None = None
        self.actor: Actors | None = None
        self.action: ExecutionActions | None = None
        self.args: dict | None = None

    async def execute(
        self,
        request_id: str,
        actor: Actors,
        action: ExecutionActions,
        args: dict,
    ) -> AsyncIterator[dict]:
        self.request_id = request_id
        self.actor = actor
        self.action = action
        self.args = args

        for message in self.messages:
            yield message


@pytest.mark.asyncio
async def test_cancel_sends_execution_id() -> None:
    response = {
        "type": "response",
        "execution_id": "execution-1",
    }
    ipc = StubIPCClient([response])

    client = ExecutionCancelClient(ipc)

    messages = [message async for message in client.execute("execution-1")]

    assert messages == [response]
    assert ipc.actor is Actors.EXECUTION
    assert ipc.action is ExecutionActions.CANCEL
    assert ipc.args == {"execution_id": "execution-1"}


@pytest.mark.asyncio
async def test_cancel_preserves_message_order() -> None:
    responses = [
        {"type": "event", "content": "Cancelling execution"},
        {"type": "event", "content": "Execution cancelled"},
        {"type": "response", "cancelled": True},
    ]
    ipc = StubIPCClient(responses)

    client = ExecutionCancelClient(ipc)

    messages = [message async for message in client.execute("execution-1")]

    assert messages == responses


@pytest.mark.asyncio
async def test_cancel_preserves_error_message() -> None:
    response = {
        "type": "error",
        "error": "Execution not found",
    }
    ipc = StubIPCClient([response])

    client = ExecutionCancelClient(ipc)

    messages = [message async for message in client.execute("execution-1")]

    assert messages == [response]


@pytest.mark.asyncio
async def test_cancel_generates_request_id() -> None:
    ipc = StubIPCClient([])
    client = ExecutionCancelClient(ipc)

    messages = [message async for message in client.execute("execution-1")]

    assert messages == []
    assert ipc.request_id is not None
    assert len(ipc.request_id) == 36


@pytest.mark.asyncio
async def test_list_sends_empty_args() -> None:
    response = {
        "type": "response",
        "executions": [],
    }
    ipc = StubIPCClient([response])

    client = ExecutionListClient(ipc)

    messages = [message async for message in client.execute()]

    assert messages == [response]
    assert ipc.actor is Actors.EXECUTION
    assert ipc.action is ExecutionActions.LIST
    assert ipc.args == {}


@pytest.mark.asyncio
async def test_list_preserves_message_order() -> None:
    responses = [
        {"type": "event", "content": "Loading executions"},
        {
            "type": "response",
            "executions": [
                {"id": "execution-1"},
                {"id": "execution-2"},
            ],
        },
    ]
    ipc = StubIPCClient(responses)

    client = ExecutionListClient(ipc)

    messages = [message async for message in client.execute()]

    assert messages == responses


@pytest.mark.asyncio
async def test_list_preserves_error_message() -> None:
    response = {
        "type": "error",
        "error": "Unable to list executions",
    }
    ipc = StubIPCClient([response])

    client = ExecutionListClient(ipc)

    messages = [message async for message in client.execute()]

    assert messages == [response]


@pytest.mark.asyncio
async def test_list_generates_request_id() -> None:
    ipc = StubIPCClient([])
    client = ExecutionListClient(ipc)

    messages = [message async for message in client.execute()]

    assert messages == []
    assert ipc.request_id is not None
    assert len(ipc.request_id) == 36
