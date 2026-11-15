from __future__ import annotations

from collections.abc import AsyncIterator

import pytest

from internal.clients.system import SystemCheckClient
from internal.models import Actors, SystemActions


class StubIPCClient:
    def __init__(self, messages: list[dict]) -> None:
        self.messages = messages
        self.calls: list[dict] = []

    async def execute(self, **kwargs) -> AsyncIterator[dict]:
        self.calls.append(kwargs)

        for message in self.messages:
            yield message


@pytest.mark.asyncio
async def test_system_check_client_sends_check_request():
    messages = [
        {"type": "accepted"},
        {"type": "completed", "status": "ok"},
    ]
    ipc_client = StubIPCClient(messages)
    client = SystemCheckClient(ipc_client)

    result = [message async for message in client.execute()]

    assert result == messages
    assert len(ipc_client.calls) == 1

    request = ipc_client.calls[0]

    assert request["actor"] == Actors.SYSTEM
    assert request["action"] == SystemActions.CHECK
    assert request["args"] == {}
    assert isinstance(request["request_id"], str)
    assert request["request_id"]


@pytest.mark.asyncio
async def test_system_check_client_generates_unique_request_ids():
    ipc_client = StubIPCClient([])
    client = SystemCheckClient(ipc_client)

    async for _ in client.execute():
        pass

    async for _ in client.execute():
        pass

    request_ids = [request["request_id"] for request in ipc_client.calls]

    assert len(request_ids) == 2
    assert len(set(request_ids)) == 2
