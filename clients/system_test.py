from collections.abc import AsyncIterator

import pytest

from clients.system import SystemCheckClient
from models import Actors, SystemActions


class StubIPCClient:
    def __init__(self, messages: list[dict]) -> None:
        self.messages = messages
        self.request_id: str | None = None
        self.actor: Actors | None = None
        self.action: SystemActions | None = None
        self.args: dict | None = None

    async def execute(
        self,
        request_id: str,
        actor: Actors,
        action: SystemActions,
        args: dict,
    ) -> AsyncIterator[dict]:
        self.request_id = request_id
        self.actor = actor
        self.action = action
        self.args = args

        for message in self.messages:
            yield message


@pytest.mark.asyncio
async def test_system_check_forwards_messages() -> None:
    expected = [
        {"type": "event", "content": "Checking system"},
        {"type": "response", "status": "ok"},
    ]
    ipc = StubIPCClient(expected)

    client = SystemCheckClient(ipc)

    messages = [message async for message in client.execute()]

    assert messages == expected
    assert messages[0] is expected[0]
    assert messages[1] is expected[1]


@pytest.mark.asyncio
async def test_system_check_passes_correct_request() -> None:
    ipc = StubIPCClient([])

    client = SystemCheckClient(ipc)

    messages = [message async for message in client.execute()]

    assert messages == []
    assert ipc.actor is Actors.SYSTEM
    assert ipc.action is SystemActions.CHECK
    assert ipc.args == {}
    assert ipc.request_id is not None
    assert len(ipc.request_id) == 36


@pytest.mark.asyncio
async def test_system_check_preserves_event_and_error_order() -> None:
    expected = [
        {"type": "event", "content": "Checking system"},
        {"type": "error", "error": "System check failed"},
    ]
    ipc = StubIPCClient(expected)

    client = SystemCheckClient(ipc)

    messages = [message async for message in client.execute()]

    assert messages == expected
    assert messages[0] is expected[0]
    assert messages[1] is expected[1]
