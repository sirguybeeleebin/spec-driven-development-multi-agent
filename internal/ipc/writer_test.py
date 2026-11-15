from __future__ import annotations

import asyncio
import json
import socket
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import pytest

from internal.ipc.writer import IPCWriter
from internal.models import MessageTypes


@asynccontextmanager
async def connected_writers() -> AsyncIterator[tuple[asyncio.StreamReader, asyncio.StreamWriter]]:
    client_socket, server_socket = socket.socketpair()

    reader, client_writer = await asyncio.open_connection(
        sock=client_socket,
    )
    _, server_writer = await asyncio.open_connection(
        sock=server_socket,
    )

    try:
        yield reader, server_writer
    finally:
        client_writer.close()
        server_writer.close()

        await asyncio.gather(
            client_writer.wait_closed(),
            server_writer.wait_closed(),
        )


async def read_message(reader: asyncio.StreamReader) -> dict:
    data = await asyncio.wait_for(reader.readline(), timeout=1)

    assert data.endswith(b"\n")

    return json.loads(data)


@pytest.mark.asyncio
async def test_accepted() -> None:
    async with connected_writers() as (reader, stream_writer):
        writer = IPCWriter(
            writer=stream_writer,
            lock=asyncio.Lock(),
        )

        await writer.accepted("request-1")

        assert await read_message(reader) == {
            "type": MessageTypes.RESPONSE,
            "request_id": "request-1",
            "status": "accepted",
        }


@pytest.mark.asyncio
async def test_event() -> None:
    async with connected_writers() as (reader, stream_writer):
        writer = IPCWriter(
            writer=stream_writer,
            lock=asyncio.Lock(),
        )
        event = {
            "message": "Agent started",
            "agent": "researcher",
        }

        await writer.event("request-1", event)

        assert await read_message(reader) == {
            "type": MessageTypes.EVENT,
            "request_id": "request-1",
            "data": event,
        }


@pytest.mark.asyncio
async def test_completed() -> None:
    async with connected_writers() as (reader, stream_writer):
        writer = IPCWriter(
            writer=stream_writer,
            lock=asyncio.Lock(),
        )
        result = {
            "status": "success",
            "files": ["main.py"],
        }

        await writer.completed("request-1", result)

        assert await read_message(reader) == {
            "type": MessageTypes.RESPONSE,
            "request_id": "request-1",
            "status": "completed",
            "data": result,
        }


@pytest.mark.asyncio
async def test_error() -> None:
    async with connected_writers() as (reader, stream_writer):
        writer = IPCWriter(
            writer=stream_writer,
            lock=asyncio.Lock(),
        )
        error = ValueError("Something went wrong")

        await writer.error("request-1", error)

        assert await read_message(reader) == {
            "type": MessageTypes.ERROR,
            "request_id": "request-1",
            "error": "Something went wrong",
        }


@pytest.mark.asyncio
async def test_serializes_concurrent_messages() -> None:
    async with connected_writers() as (reader, stream_writer):
        writer = IPCWriter(
            writer=stream_writer,
            lock=asyncio.Lock(),
        )

        await asyncio.gather(
            writer.accepted("request-1"),
            writer.event("request-2", {"message": "event"}),
            writer.completed("request-3", {"status": "success"}),
            writer.error("request-4", RuntimeError("failure")),
        )

        messages = [await read_message(reader) for _ in range(4)]

        assert {message["request_id"] for message in messages} == {
            "request-1",
            "request-2",
            "request-3",
            "request-4",
        }

        assert {message["type"] for message in messages} == {
            MessageTypes.RESPONSE,
            MessageTypes.EVENT,
            MessageTypes.ERROR,
        }


@pytest.mark.asyncio
async def test_preserves_message_order() -> None:
    async with connected_writers() as (reader, stream_writer):
        writer = IPCWriter(
            writer=stream_writer,
            lock=asyncio.Lock(),
        )

        await writer.accepted("request-1")
        await writer.event("request-1", {"message": "started"})
        await writer.completed("request-1", {"status": "success"})

        messages = [await read_message(reader) for _ in range(3)]

        assert [messages[0]["status"], messages[2]["status"]] == [
            "accepted",
            "completed",
        ]
        assert messages[1]["data"] == {"message": "started"}


@pytest.mark.asyncio
async def test_sends_multiple_messages_as_json_lines() -> None:
    async with connected_writers() as (reader, stream_writer):
        writer = IPCWriter(
            writer=stream_writer,
            lock=asyncio.Lock(),
        )

        await writer.accepted("request-1")
        await writer.accepted("request-2")

        first = await asyncio.wait_for(reader.readline(), timeout=1)
        second = await asyncio.wait_for(reader.readline(), timeout=1)

        assert first.endswith(b"\n")
        assert second.endswith(b"\n")

        assert json.loads(first)["request_id"] == "request-1"
        assert json.loads(second)["request_id"] == "request-2"
