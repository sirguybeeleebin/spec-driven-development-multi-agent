from __future__ import annotations

import asyncio
import json
from asyncio import StreamReader, StreamWriter
from pathlib import Path

import pytest

from internal.ipc.client import IPCClient


@pytest.fixture
def socket_path(tmp_path: Path) -> Path:
    return tmp_path / "client.sock"


@pytest.mark.asyncio
async def test_connect_to_server(socket_path):
    connected = asyncio.Event()

    async def handle_connection(
        reader: StreamReader,
        writer: StreamWriter,
    ) -> None:
        connected.set()
        writer.close()
        await writer.wait_closed()

    server = await asyncio.start_unix_server(
        handle_connection,
        path=str(socket_path),
    )

    try:
        async with IPCClient(str(socket_path)):
            await asyncio.wait_for(connected.wait(), timeout=2)
    finally:
        server.close()
        await server.wait_closed()


@pytest.mark.asyncio
async def test_send_message(socket_path):
    received = asyncio.Future()

    async def handle_connection(
        reader: StreamReader,
        writer: StreamWriter,
    ) -> None:
        line = await reader.readline()
        received.set_result(json.loads(line))

        writer.close()
        await writer.wait_closed()

    server = await asyncio.start_unix_server(
        handle_connection,
        path=str(socket_path),
    )

    message = {
        "command": "TASK_RUN",
        "args": {"task_id": "001"},
    }

    try:
        async with IPCClient(str(socket_path)) as client:
            await client.send(message)

        assert await asyncio.wait_for(received, timeout=2) == message
    finally:
        server.close()
        await server.wait_closed()


@pytest.mark.asyncio
async def test_receive_message(socket_path):
    message = {
        "type": "result",
        "data": {"task_id": "001"},
    }

    async def handle_connection(
        reader: StreamReader,
        writer: StreamWriter,
    ) -> None:
        writer.write(json.dumps(message).encode() + b"\n")
        await writer.drain()

        writer.close()
        await writer.wait_closed()

    server = await asyncio.start_unix_server(
        handle_connection,
        path=str(socket_path),
    )

    try:
        async with IPCClient(str(socket_path)) as client:
            response = await client.receive()

        assert response == message
    finally:
        server.close()
        await server.wait_closed()


@pytest.mark.asyncio
async def test_send_and_receive_multiple_messages(socket_path):
    async def handle_connection(
        reader: StreamReader,
        writer: StreamWriter,
    ) -> None:
        while line := await reader.readline():
            message = json.loads(line)

            writer.write(
                json.dumps(
                    {"type": "result", "data": message},
                ).encode()
                + b"\n"
            )
            await writer.drain()

        writer.close()
        await writer.wait_closed()

    server = await asyncio.start_unix_server(
        handle_connection,
        path=str(socket_path),
    )

    messages = [
        {"command": "TASK_RUN", "args": {"task_id": "001"}},
        {"command": "WORKFLOW_RUN", "args": {"workflow_id": "002"}},
        {"command": "TASK_BUILD", "args": {"task_id": "003"}},
    ]

    try:
        async with IPCClient(str(socket_path)) as client:
            for message in messages:
                await client.send(message)

                response = await client.receive()

                assert response == {
                    "type": "result",
                    "data": message,
                }
    finally:
        server.close()
        await server.wait_closed()


@pytest.mark.asyncio
async def test_connection_remains_open_after_receive(socket_path):
    async def handle_connection(
        reader: StreamReader,
        writer: StreamWriter,
    ) -> None:
        while _ := await reader.readline():
            writer.write(json.dumps({"type": "result"}).encode() + b"\n")
            await writer.drain()

        writer.close()
        await writer.wait_closed()

    server = await asyncio.start_unix_server(
        handle_connection,
        path=str(socket_path),
    )

    try:
        async with IPCClient(str(socket_path)) as client:
            await client.send({"command": "TASK_RUN"})
            first_response = await client.receive()

            await client.send({"command": "WORKFLOW_RUN"})
            second_response = await client.receive()

        assert first_response == {"type": "result"}
        assert second_response == {"type": "result"}
    finally:
        server.close()
        await server.wait_closed()


@pytest.mark.asyncio
async def test_close_connection_on_context_exit(socket_path):
    disconnected = asyncio.Event()

    async def handle_connection(
        reader: StreamReader,
        writer: StreamWriter,
    ) -> None:
        await reader.read()
        disconnected.set()

        writer.close()
        await writer.wait_closed()

    server = await asyncio.start_unix_server(
        handle_connection,
        path=str(socket_path),
    )

    try:
        async with IPCClient(str(socket_path)):
            pass

        await asyncio.wait_for(disconnected.wait(), timeout=2)
    finally:
        server.close()
        await server.wait_closed()


@pytest.mark.asyncio
async def test_send_without_connection_raises_error():
    client = IPCClient("/tmp/nonexistent.sock")

    with pytest.raises(RuntimeError):
        await client.send({"command": "TASK_RUN"})


@pytest.mark.asyncio
async def test_receive_without_connection_raises_error():
    client = IPCClient("/tmp/nonexistent.sock")

    with pytest.raises(RuntimeError):
        await client.receive()


@pytest.mark.asyncio
async def test_receive_after_server_closes_connection(socket_path):
    async def handle_connection(
        reader: StreamReader,
        writer: StreamWriter,
    ) -> None:
        writer.close()
        await writer.wait_closed()

    server = await asyncio.start_unix_server(
        handle_connection,
        path=str(socket_path),
    )

    try:
        async with IPCClient(str(socket_path)) as client:
            with pytest.raises(ConnectionError):
                await client.receive()
    finally:
        server.close()
        await server.wait_closed()


@pytest.mark.asyncio
async def test_send_non_ascii_message(socket_path):
    received = asyncio.Future()

    async def handle_connection(
        reader: StreamReader,
        writer: StreamWriter,
    ) -> None:
        line = await reader.readline()
        received.set_result(json.loads(line))

        writer.close()
        await writer.wait_closed()

    server = await asyncio.start_unix_server(
        handle_connection,
        path=str(socket_path),
    )

    message = {
        "type": "log",
        "message": "Выполнение задачи",
    }

    try:
        async with IPCClient(str(socket_path)) as client:
            await client.send(message)

        assert await asyncio.wait_for(received, timeout=2) == message
    finally:
        server.close()
        await server.wait_closed()
