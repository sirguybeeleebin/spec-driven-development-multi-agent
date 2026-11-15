from __future__ import annotations

import asyncio
import json
from pathlib import Path

import pytest

from internal.ipc.channel import IPChannel


@pytest.mark.asyncio
async def test_context_manager_connects_to_server(tmp_path: Path):
    socket_path = tmp_path / "server.sock"
    connected = asyncio.Event()

    async def handle_connection(
        reader: asyncio.StreamReader,
        writer: asyncio.StreamWriter,
    ) -> None:
        connected.set()
        writer.close()
        await writer.wait_closed()

    server = await asyncio.start_unix_server(
        handle_connection,
        path=str(socket_path),
    )

    try:
        async with IPChannel(socket_path=socket_path):
            await asyncio.wait_for(connected.wait(), timeout=1)
    finally:
        server.close()
        await server.wait_closed()


@pytest.mark.asyncio
async def test_send_sends_json_message(tmp_path: Path):
    socket_path = tmp_path / "server.sock"
    received = asyncio.Future()

    async def handle_connection(
        reader: asyncio.StreamReader,
        writer: asyncio.StreamWriter,
    ) -> None:
        data = await reader.readline()
        received.set_result(json.loads(data))
        writer.close()
        await writer.wait_closed()

    server = await asyncio.start_unix_server(
        handle_connection,
        path=str(socket_path),
    )

    message = {
        "request_id": "123",
        "actor": "system",
        "action": "check",
        "args": {},
    }

    try:
        async with IPChannel(socket_path=socket_path) as channel:
            await channel.send(message)

        result = await asyncio.wait_for(received, timeout=1)

        assert result == message
    finally:
        server.close()
        await server.wait_closed()


@pytest.mark.asyncio
async def test_send_preserves_unicode(tmp_path: Path):
    socket_path = tmp_path / "server.sock"
    received = asyncio.Future()

    async def handle_connection(
        reader: asyncio.StreamReader,
        writer: asyncio.StreamWriter,
    ) -> None:
        data = await reader.readline()
        received.set_result(json.loads(data))
        writer.close()
        await writer.wait_closed()

    server = await asyncio.start_unix_server(
        handle_connection,
        path=str(socket_path),
    )

    message = {"content": "Привет, мир! 你好"}

    try:
        async with IPChannel(socket_path=socket_path) as channel:
            await channel.send(message)

        result = await asyncio.wait_for(received, timeout=1)

        assert result == message
    finally:
        server.close()
        await server.wait_closed()


@pytest.mark.asyncio
async def test_receive_returns_json_message(tmp_path: Path):
    socket_path = tmp_path / "server.sock"

    message = {
        "type": "response",
        "request_id": "123",
        "status": "accepted",
    }

    async def handle_connection(
        reader: asyncio.StreamReader,
        writer: asyncio.StreamWriter,
    ) -> None:
        writer.write(json.dumps(message).encode("utf-8") + b"\n")
        await writer.drain()
        writer.close()
        await writer.wait_closed()

    server = await asyncio.start_unix_server(
        handle_connection,
        path=str(socket_path),
    )

    try:
        async with IPChannel(socket_path=socket_path) as channel:
            result = await channel.receive()

        assert result == message
    finally:
        server.close()
        await server.wait_closed()


@pytest.mark.asyncio
async def test_receive_preserves_unicode(tmp_path: Path):
    socket_path = tmp_path / "server.sock"

    message = {"content": "Привет, мир! 你好"}

    async def handle_connection(
        reader: asyncio.StreamReader,
        writer: asyncio.StreamWriter,
    ) -> None:
        writer.write(json.dumps(message, ensure_ascii=False).encode("utf-8") + b"\n")
        await writer.drain()
        writer.close()
        await writer.wait_closed()

    server = await asyncio.start_unix_server(
        handle_connection,
        path=str(socket_path),
    )

    try:
        async with IPChannel(socket_path=socket_path) as channel:
            result = await channel.receive()

        assert result == message
    finally:
        server.close()
        await server.wait_closed()


@pytest.mark.asyncio
async def test_receive_rejects_non_object_json(tmp_path: Path):
    socket_path = tmp_path / "server.sock"

    async def handle_connection(
        reader: asyncio.StreamReader,
        writer: asyncio.StreamWriter,
    ) -> None:
        writer.write(b'["not", "an", "object"]\n')
        await writer.drain()
        writer.close()
        await writer.wait_closed()

    server = await asyncio.start_unix_server(
        handle_connection,
        path=str(socket_path),
    )

    try:
        async with IPChannel(socket_path=socket_path) as channel:
            with pytest.raises(
                ValueError,
                match="Server message must be a JSON object",
            ):
                await channel.receive()
    finally:
        server.close()
        await server.wait_closed()


@pytest.mark.asyncio
async def test_receive_propagates_invalid_json_error(tmp_path: Path):
    socket_path = tmp_path / "server.sock"

    async def handle_connection(
        reader: asyncio.StreamReader,
        writer: asyncio.StreamWriter,
    ) -> None:
        writer.write(b"invalid json\n")
        await writer.drain()
        writer.close()
        await writer.wait_closed()

    server = await asyncio.start_unix_server(
        handle_connection,
        path=str(socket_path),
    )

    try:
        async with IPChannel(socket_path=socket_path) as channel:
            with pytest.raises(json.JSONDecodeError):
                await channel.receive()
    finally:
        server.close()
        await server.wait_closed()


@pytest.mark.asyncio
async def test_receive_raises_when_server_closes_connection(tmp_path: Path):
    socket_path = tmp_path / "server.sock"

    async def handle_connection(
        reader: asyncio.StreamReader,
        writer: asyncio.StreamWriter,
    ) -> None:
        writer.close()
        await writer.wait_closed()

    server = await asyncio.start_unix_server(
        handle_connection,
        path=str(socket_path),
    )

    try:
        async with IPChannel(socket_path=socket_path) as channel:
            with pytest.raises(
                ConnectionError,
                match="Server closed the connection",
            ):
                await channel.receive()
    finally:
        server.close()
        await server.wait_closed()


@pytest.mark.asyncio
async def test_send_raises_when_channel_is_not_connected(tmp_path: Path):
    channel = IPChannel(socket_path=tmp_path / "server.sock")

    with pytest.raises(RuntimeError, match="Channel is not connected"):
        await channel.send({"action": "check"})


@pytest.mark.asyncio
async def test_receive_raises_when_channel_is_not_connected(tmp_path: Path):
    channel = IPChannel(socket_path=tmp_path / "server.sock")

    with pytest.raises(RuntimeError, match="Channel is not connected"):
        await channel.receive()


@pytest.mark.asyncio
async def test_close_without_connection_does_nothing(tmp_path: Path):
    channel = IPChannel(socket_path=tmp_path / "server.sock")

    await channel.close()


@pytest.mark.asyncio
async def test_context_manager_closes_connection(tmp_path: Path):
    socket_path = tmp_path / "server.sock"
    disconnected = asyncio.Event()

    async def handle_connection(
        reader: asyncio.StreamReader,
        writer: asyncio.StreamWriter,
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
        async with IPChannel(socket_path=socket_path):
            pass

        await asyncio.wait_for(disconnected.wait(), timeout=1)
    finally:
        server.close()
        await server.wait_closed()


@pytest.mark.asyncio
async def test_send_and_receive_multiple_messages(tmp_path: Path):
    socket_path = tmp_path / "server.sock"

    async def handle_connection(
        reader: asyncio.StreamReader,
        writer: asyncio.StreamWriter,
    ) -> None:
        while data := await reader.readline():
            message = json.loads(data)
            response = {
                "request_id": message["request_id"],
                "status": "completed",
            }
            writer.write(json.dumps(response).encode("utf-8") + b"\n")
            await writer.drain()

        writer.close()
        await writer.wait_closed()

    server = await asyncio.start_unix_server(
        handle_connection,
        path=str(socket_path),
    )

    try:
        async with IPChannel(socket_path=socket_path) as channel:
            for request_id in ("1", "2", "3"):
                await channel.send(
                    {
                        "request_id": request_id,
                        "action": "check",
                        "args": {},
                    }
                )

                response = await channel.receive()

                assert response == {
                    "request_id": request_id,
                    "status": "completed",
                }
    finally:
        server.close()
        await server.wait_closed()
