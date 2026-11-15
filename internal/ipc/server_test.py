from __future__ import annotations

import asyncio
import json
import socket

import pytest

from internal.ipc.server import IPCServer, IPCStreamWriter
from internal.models import MessageTypes


class RecordingPool:
    def __init__(self) -> None:
        self.started = False
        self.stopped = False
        self.requests: list[dict] = []

    async def start(self) -> None:
        self.started = True

    async def submit(self, request: dict, writer: IPCStreamWriter) -> None:
        self.requests.append(request)

        request_id = request["request_id"]

        await writer.accepted(request_id)
        await writer.event(
            request_id,
            {"message": "Request received"},
        )
        await writer.completed(
            request_id,
            {"status": "success"},
        )

    async def shutdown(self) -> None:
        self.stopped = True


def create_server_socket() -> socket.socket:
    server_socket = socket.socket(
        socket.AF_INET,
        socket.SOCK_STREAM,
    )
    server_socket.setsockopt(
        socket.SOL_SOCKET,
        socket.SO_REUSEADDR,
        1,
    )
    server_socket.bind(("127.0.0.1", 0))
    server_socket.listen()
    server_socket.setblocking(False)

    return server_socket


async def connect_client(
    server_socket: socket.socket,
) -> tuple[asyncio.StreamReader, asyncio.StreamWriter]:
    address = server_socket.getsockname()

    return await asyncio.open_connection(
        address[0],
        address[1],
    )


async def read_message(reader: asyncio.StreamReader) -> dict:
    line = await asyncio.wait_for(
        reader.readline(),
        timeout=1,
    )

    assert line.endswith(b"\n")

    return json.loads(line)


async def close_writer(writer: asyncio.StreamWriter) -> None:
    writer.close()
    await writer.wait_closed()


@pytest.mark.asyncio
async def test_stream_writer_accepted() -> None:
    server_socket, client_socket = socket.socketpair()

    reader, client_writer = await asyncio.open_connection(
        sock=client_socket,
    )
    _, server_writer = await asyncio.open_connection(
        sock=server_socket,
    )

    try:
        writer = IPCStreamWriter(
            server_writer,
            asyncio.Lock(),
        )

        await writer.accepted("request-1")

        assert await read_message(reader) == {
            "type": MessageTypes.RESPONSE,
            "request_id": "request-1",
            "status": "accepted",
        }
    finally:
        await close_writer(client_writer)
        await close_writer(server_writer)


@pytest.mark.asyncio
async def test_stream_writer_event() -> None:
    server_socket, client_socket = socket.socketpair()

    reader, client_writer = await asyncio.open_connection(
        sock=client_socket,
    )
    _, server_writer = await asyncio.open_connection(
        sock=server_socket,
    )

    try:
        writer = IPCStreamWriter(
            server_writer,
            asyncio.Lock(),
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
    finally:
        await close_writer(client_writer)
        await close_writer(server_writer)


@pytest.mark.asyncio
async def test_stream_writer_completed() -> None:
    server_socket, client_socket = socket.socketpair()

    reader, client_writer = await asyncio.open_connection(
        sock=client_socket,
    )
    _, server_writer = await asyncio.open_connection(
        sock=server_socket,
    )

    try:
        writer = IPCStreamWriter(
            server_writer,
            asyncio.Lock(),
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
    finally:
        await close_writer(client_writer)
        await close_writer(server_writer)


@pytest.mark.asyncio
async def test_stream_writer_error() -> None:
    server_socket, client_socket = socket.socketpair()

    reader, client_writer = await asyncio.open_connection(
        sock=client_socket,
    )
    _, server_writer = await asyncio.open_connection(
        sock=server_socket,
    )

    try:
        writer = IPCStreamWriter(
            server_writer,
            asyncio.Lock(),
        )

        await writer.error(
            "request-1",
            ValueError("Something went wrong"),
        )

        assert await read_message(reader) == {
            "type": MessageTypes.ERROR,
            "request_id": "request-1",
            "error": "Something went wrong",
        }
    finally:
        await close_writer(client_writer)
        await close_writer(server_writer)


@pytest.mark.asyncio
async def test_stream_writer_serializes_concurrent_messages() -> None:
    server_socket, client_socket = socket.socketpair()

    reader, client_writer = await asyncio.open_connection(
        sock=client_socket,
    )
    _, server_writer = await asyncio.open_connection(
        sock=server_socket,
    )

    try:
        writer = IPCStreamWriter(
            server_writer,
            asyncio.Lock(),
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
    finally:
        await close_writer(client_writer)
        await close_writer(server_writer)


@pytest.mark.asyncio
async def test_server_starts_and_shuts_down_pool() -> None:
    server_socket = create_server_socket()
    pool = RecordingPool()
    shutdown_event = asyncio.Event()

    server = IPCServer(
        server_socket,
        pool,
        shutdown_event,
    )

    server_task = asyncio.create_task(server.run())

    try:
        await asyncio.sleep(0)

        assert pool.started
        assert not pool.stopped
    finally:
        shutdown_event.set()
        await asyncio.wait_for(server_task, timeout=1)

    assert pool.stopped
    assert server_socket.fileno() == -1


@pytest.mark.asyncio
async def test_server_accepts_connection_and_processes_request() -> None:
    server_socket = create_server_socket()
    pool = RecordingPool()
    shutdown_event = asyncio.Event()

    server = IPCServer(
        server_socket,
        pool,
        shutdown_event,
    )

    server_task = asyncio.create_task(server.run())
    reader = None
    client_writer = None

    try:
        reader, client_writer = await connect_client(server_socket)

        request = {
            "request_id": "request-1",
            "actor": "task",
            "action": "run",
            "args": {"task_id": "001"},
        }

        client_writer.write(json.dumps(request).encode() + b"\n")
        await client_writer.drain()

        assert await read_message(reader) == {
            "type": MessageTypes.RESPONSE,
            "request_id": "request-1",
            "status": "accepted",
        }

        assert await read_message(reader) == {
            "type": MessageTypes.EVENT,
            "request_id": "request-1",
            "data": {"message": "Request received"},
        }

        assert await read_message(reader) == {
            "type": MessageTypes.RESPONSE,
            "request_id": "request-1",
            "status": "completed",
            "data": {"status": "success"},
        }

        assert pool.requests == [request]
    finally:
        shutdown_event.set()

        if client_writer is not None:
            await close_writer(client_writer)

        await asyncio.wait_for(server_task, timeout=1)

    assert pool.stopped


@pytest.mark.asyncio
async def test_server_processes_multiple_requests_from_same_connection() -> None:
    server_socket = create_server_socket()
    pool = RecordingPool()
    shutdown_event = asyncio.Event()

    server = IPCServer(
        server_socket,
        pool,
        shutdown_event,
    )

    server_task = asyncio.create_task(server.run())
    reader = None
    client_writer = None

    try:
        reader, client_writer = await connect_client(server_socket)

        requests = [
            {
                "request_id": "request-1",
                "action": "run",
            },
            {
                "request_id": "request-2",
                "action": "run",
            },
        ]

        for request in requests:
            client_writer.write(json.dumps(request).encode() + b"\n")

        await client_writer.drain()

        for request in requests:
            assert await read_message(reader) == {
                "type": MessageTypes.RESPONSE,
                "request_id": request["request_id"],
                "status": "accepted",
            }

            assert await read_message(reader) == {
                "type": MessageTypes.EVENT,
                "request_id": request["request_id"],
                "data": {"message": "Request received"},
            }

            assert await read_message(reader) == {
                "type": MessageTypes.RESPONSE,
                "request_id": request["request_id"],
                "status": "completed",
                "data": {"status": "success"},
            }

        assert pool.requests == requests
    finally:
        shutdown_event.set()

        if client_writer is not None:
            await close_writer(client_writer)

        await asyncio.wait_for(server_task, timeout=1)


@pytest.mark.asyncio
async def test_server_accepts_multiple_connections() -> None:
    server_socket = create_server_socket()
    pool = RecordingPool()
    shutdown_event = asyncio.Event()

    server = IPCServer(
        server_socket,
        pool,
        shutdown_event,
    )

    server_task = asyncio.create_task(server.run())
    clients: list[asyncio.StreamWriter] = []

    try:
        first_reader, first_writer = await connect_client(server_socket)
        second_reader, second_writer = await connect_client(server_socket)

        clients.extend([first_writer, second_writer])

        requests = [
            {"request_id": "request-1"},
            {"request_id": "request-2"},
        ]

        first_writer.write(json.dumps(requests[0]).encode() + b"\n")
        second_writer.write(json.dumps(requests[1]).encode() + b"\n")

        await first_writer.drain()
        await second_writer.drain()

        first_messages = [await read_message(first_reader) for _ in range(3)]
        second_messages = [await read_message(second_reader) for _ in range(3)]

        assert first_messages[0]["request_id"] == "request-1"
        assert second_messages[0]["request_id"] == "request-2"

        assert first_messages[0]["status"] == "accepted"
        assert second_messages[0]["status"] == "accepted"

        assert first_messages[2]["status"] == "completed"
        assert second_messages[2]["status"] == "completed"

        assert {request["request_id"] for request in pool.requests} == {
            "request-1",
            "request-2",
        }
    finally:
        shutdown_event.set()

        for writer in clients:
            await close_writer(writer)

        await asyncio.wait_for(server_task, timeout=1)


@pytest.mark.asyncio
async def test_server_closes_connection_on_invalid_json() -> None:
    server_socket = create_server_socket()
    pool = RecordingPool()
    shutdown_event = asyncio.Event()

    server = IPCServer(
        server_socket,
        pool,
        shutdown_event,
    )

    server_task = asyncio.create_task(server.run())
    client_writer = None

    try:
        reader, client_writer = await connect_client(server_socket)

        client_writer.write(b"{invalid json}\n")
        await client_writer.drain()

        assert (
            await asyncio.wait_for(
                reader.read(),
                timeout=1,
            )
            == b""
        )

        assert pool.requests == []
    finally:
        shutdown_event.set()

        if client_writer is not None:
            await close_writer(client_writer)

        await asyncio.wait_for(server_task, timeout=1)


@pytest.mark.asyncio
async def test_server_handles_client_disconnect() -> None:
    server_socket = create_server_socket()
    pool = RecordingPool()
    shutdown_event = asyncio.Event()

    server = IPCServer(
        server_socket,
        pool,
        shutdown_event,
    )

    server_task = asyncio.create_task(server.run())
    client_writer = None

    try:
        reader, client_writer = await connect_client(server_socket)

        await close_writer(client_writer)
        client_writer = None

        assert (
            await asyncio.wait_for(
                reader.read(),
                timeout=1,
            )
            == b""
        )

        assert pool.started
        assert not server_task.done()
    finally:
        shutdown_event.set()

        if client_writer is not None:
            await close_writer(client_writer)

        await asyncio.wait_for(server_task, timeout=1)

    assert pool.stopped


@pytest.mark.asyncio
async def test_server_shutdown_closes_active_connections() -> None:
    server_socket = create_server_socket()
    pool = RecordingPool()
    shutdown_event = asyncio.Event()

    server = IPCServer(
        server_socket,
        pool,
        shutdown_event,
    )

    server_task = asyncio.create_task(server.run())
    client_writer = None

    try:
        reader, client_writer = await connect_client(server_socket)

        await asyncio.sleep(0)

        shutdown_event.set()

        assert (
            await asyncio.wait_for(
                reader.read(),
                timeout=1,
            )
            == b""
        )

        await asyncio.wait_for(server_task, timeout=1)
        client_writer = None
    finally:
        shutdown_event.set()

        if client_writer is not None:
            await close_writer(client_writer)

        if not server_task.done():
            await asyncio.wait_for(server_task, timeout=1)

    assert pool.stopped
    assert server_socket.fileno() == -1


@pytest.mark.asyncio
async def test_server_shutdown_without_starting_pool() -> None:
    server_socket = create_server_socket()
    pool = RecordingPool()
    shutdown_event = asyncio.Event()
    shutdown_event.set()

    server = IPCServer(
        server_socket,
        pool,
        shutdown_event,
    )

    await asyncio.wait_for(server.run(), timeout=1)

    assert pool.started
    assert pool.stopped
    assert server_socket.fileno() == -1
