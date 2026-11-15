from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from pathlib import Path

from internal.ipc.client import IPCClient
from internal.models import Actors, MessageTypes, SpecificationActions


class StubIPCChannel:
    def __init__(self, responses: list[dict]) -> None:
        self.responses = responses
        self.sent: list[tuple[str, dict]] = []

    async def send(self, request_id: str, message: dict) -> None:
        self.sent.append((request_id, message))

    def recv(self, request_id: str) -> AsyncIterator[dict]:
        async def iterator() -> AsyncIterator[dict]:
            for response in self.responses:
                yield response

        return iterator()


def test_execute_sends_request() -> None:
    async def run() -> None:
        root = Path("/project")
        channel = StubIPCChannel([])
        client = IPCClient(channel, root)

        request_id = "request-1"
        actor = Actors.SPECIFICATION
        action = SpecificationActions.GET_STATE
        args = {"specification_id": "specification-1"}

        responses = [
            response
            async for response in client.execute(
                request_id,
                actor,
                action,
                args,
            )
        ]

        assert responses == []
        assert channel.sent == [
            (
                request_id,
                {
                    "type": MessageTypes.REQUEST,
                    "request_id": request_id,
                    "actor": actor,
                    "action": action,
                    "root": str(root),
                    "args": args,
                },
            )
        ]

    asyncio.run(run())


def test_execute_yields_events_and_response() -> None:
    async def run() -> None:
        event = {
            "type": MessageTypes.EVENT,
            "data": {"status": "running"},
        }
        response = {
            "type": MessageTypes.RESPONSE,
            "data": {"status": "completed"},
        }

        channel = StubIPCChannel([event, response])
        client = IPCClient(channel, Path("/project"))

        responses = [
            item
            async for item in client.execute(
                "request-1",
                Actors.SPECIFICATION,
                SpecificationActions.GET_STATE,
                {},
            )
        ]

        assert responses == [event, response]

    asyncio.run(run())


def test_execute_stops_after_response() -> None:
    async def run() -> None:
        event = {
            "type": MessageTypes.EVENT,
            "data": {"status": "running"},
        }
        response = {
            "type": MessageTypes.RESPONSE,
            "data": {"status": "completed"},
        }
        unexpected_event = {
            "type": MessageTypes.EVENT,
            "data": {"status": "unexpected"},
        }

        channel = StubIPCChannel([event, response, unexpected_event])
        client = IPCClient(channel, Path("/project"))

        responses = [
            item
            async for item in client.execute(
                "request-1",
                Actors.SPECIFICATION,
                SpecificationActions.GET_STATE,
                {},
            )
        ]

        assert responses == [event, response]

    asyncio.run(run())


def test_execute_yields_multiple_events() -> None:
    async def run() -> None:
        events = [
            {
                "type": MessageTypes.EVENT,
                "data": {"status": "accepted"},
            },
            {
                "type": MessageTypes.EVENT,
                "data": {"status": "running"},
            },
        ]

        channel = StubIPCChannel(events)
        client = IPCClient(channel, Path("/project"))

        responses = [
            item
            async for item in client.execute(
                "request-1",
                Actors.SPECIFICATION,
                SpecificationActions.GET_STATE,
                {},
            )
        ]

        assert responses == events

    asyncio.run(run())


def test_execute_yields_error_and_stops() -> None:
    async def run() -> None:
        event = {
            "type": MessageTypes.EVENT,
            "data": {"status": "running"},
        }
        error = {
            "type": MessageTypes.ERROR,
            "data": {"message": "Execution failed"},
        }
        unexpected_event = {
            "type": MessageTypes.EVENT,
            "data": {"status": "unexpected"},
        }

        channel = StubIPCChannel([event, error, unexpected_event])
        client = IPCClient(channel, Path("/project"))

        responses = [
            item
            async for item in client.execute(
                "request-1",
                Actors.SPECIFICATION,
                SpecificationActions.GET_STATE,
                {},
            )
        ]

        assert responses == [event, error]

    asyncio.run(run())
