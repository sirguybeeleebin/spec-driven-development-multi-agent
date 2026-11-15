from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from pathlib import Path

from ipc.client import IPCClient
from models import (
    Actors,
    MessageTypes,
    SystemActions,
)


class StubIPCChannel:
    def __init__(
        self,
        responses: list[dict] | None = None,
    ) -> None:
        self.sent: list[tuple[str, dict]] = []
        self.responses = responses or []
        self.received_request_ids: list[str] = []

    async def send(
        self,
        request_id: str,
        message: dict,
    ) -> None:
        self.sent.append((request_id, message))

    async def _responses(self) -> AsyncIterator[dict]:
        for response in self.responses:
            yield response

    def recv(self, request_id: str) -> AsyncIterator[dict]:
        self.received_request_ids.append(request_id)
        return self._responses()


def test_execute_sends_request() -> None:
    async def check() -> None:
        root = Path("/workspace")
        channel = StubIPCChannel()
        client = IPCClient(channel, root)

        request_id = "request-1"
        args = {"component_id": "component-1"}

        async for _ in client.execute(
            request_id,
            Actors.SYSTEM,
            SystemActions.CHECK,
            args,
        ):
            pass

        assert channel.sent == [
            (
                request_id,
                {
                    "type": MessageTypes.REQUEST.value,
                    "request_id": request_id,
                    "actor": Actors.SYSTEM.value,
                    "action": SystemActions.CHECK.value,
                    "root": str(root),
                    "args": args,
                },
            ),
        ]

    asyncio.run(check())


def test_execute_yields_events() -> None:
    async def check() -> None:
        event = {
            "type": MessageTypes.EVENT.value,
            "request_id": "request-1",
            "data": {"status": "running"},
        }
        response = {
            "type": MessageTypes.RESPONSE.value,
            "request_id": "request-1",
            "data": {"status": "completed"},
        }

        channel = StubIPCChannel([event, response])
        client = IPCClient(channel, Path("/workspace"))

        messages = [
            message
            async for message in client.execute(
                "request-1",
                Actors.SYSTEM,
                SystemActions.CHECK,
                {},
            )
        ]

        assert messages == [event, response]

    asyncio.run(check())


def test_execute_continues_after_event() -> None:
    async def check() -> None:
        event_1 = {
            "type": MessageTypes.EVENT.value,
            "data": {"step": 1},
        }
        event_2 = {
            "type": MessageTypes.EVENT.value,
            "data": {"step": 2},
        }
        response = {
            "type": MessageTypes.RESPONSE.value,
            "data": {"status": "completed"},
        }

        channel = StubIPCChannel([event_1, event_2, response])
        client = IPCClient(channel, Path("/workspace"))

        messages = [
            message
            async for message in client.execute(
                "request-1",
                Actors.SYSTEM,
                SystemActions.CHECK,
                {},
            )
        ]

        assert messages == [event_1, event_2, response]

    asyncio.run(check())


def test_execute_returns_after_response() -> None:
    async def check() -> None:
        response = {
            "type": MessageTypes.RESPONSE.value,
            "data": {"status": "completed"},
        }
        unexpected = {
            "type": MessageTypes.EVENT.value,
            "data": {"status": "unexpected"},
        }

        channel = StubIPCChannel([response, unexpected])
        client = IPCClient(channel, Path("/workspace"))

        messages = [
            message
            async for message in client.execute(
                "request-1",
                Actors.SYSTEM,
                SystemActions.CHECK,
                {},
            )
        ]

        assert messages == [response]

    asyncio.run(check())


def test_execute_returns_after_error() -> None:
    async def check() -> None:
        error = {
            "type": MessageTypes.ERROR.value,
            "request_id": "request-1",
            "error": "Something went wrong",
        }
        unexpected = {
            "type": MessageTypes.EVENT.value,
            "request_id": "request-1",
            "data": {"status": "unexpected"},
        }

        channel = StubIPCChannel([error, unexpected])
        client = IPCClient(channel, Path("/workspace"))

        messages = [
            message
            async for message in client.execute(
                "request-1",
                Actors.SYSTEM,
                SystemActions.CHECK,
                {},
            )
        ]

        assert messages == [error]

    asyncio.run(check())


def test_execute_ignores_unknown_message_types() -> None:
    async def check() -> None:
        unknown = {
            "type": "unknown",
            "request_id": "request-1",
        }
        response = {
            "type": MessageTypes.RESPONSE.value,
            "request_id": "request-1",
        }

        channel = StubIPCChannel([unknown, response])
        client = IPCClient(channel, Path("/workspace"))

        messages = [
            message
            async for message in client.execute(
                "request-1",
                Actors.SYSTEM,
                SystemActions.CHECK,
                {},
            )
        ]

        assert messages == [response]

    asyncio.run(check())


def test_execute_uses_request_id_for_channel() -> None:
    async def check() -> None:
        request_id = "request-123"
        channel = StubIPCChannel()
        client = IPCClient(channel, Path("/workspace"))

        async for _ in client.execute(
            request_id,
            Actors.SYSTEM,
            SystemActions.CHECK,
            {},
        ):
            pass

        assert channel.sent[0][0] == request_id
        assert channel.received_request_ids == [request_id]

    asyncio.run(check())


def test_execute_preserves_args() -> None:
    async def check() -> None:
        args = {
            "name": "User Management",
            "nested": {
                "enabled": True,
                "items": [1, 2, 3],
            },
        }

        channel = StubIPCChannel()
        client = IPCClient(channel, Path("/workspace"))

        async for _ in client.execute(
            "request-1",
            Actors.SYSTEM,
            SystemActions.CHECK,
            args,
        ):
            pass

        assert channel.sent[0][1]["args"] is args

    asyncio.run(check())


def test_execute_uses_root_as_string() -> None:
    async def check() -> None:
        root = Path("/tmp/project")
        channel = StubIPCChannel()
        client = IPCClient(channel, root)

        async for _ in client.execute(
            "request-1",
            Actors.SYSTEM,
            SystemActions.CHECK,
            {},
        ):
            pass

        assert channel.sent[0][1]["root"] == str(root)

    asyncio.run(check())


def test_execute_does_not_receive_before_iteration() -> None:
    async def check() -> None:
        channel = StubIPCChannel()
        client = IPCClient(channel, Path("/workspace"))

        result = client.execute(
            "request-1",
            Actors.SYSTEM,
            SystemActions.CHECK,
            {},
        )

        assert channel.sent == []
        assert channel.received_request_ids == []

        await result.aclose()

        assert channel.sent == []
        assert channel.received_request_ids == []

    asyncio.run(check())
