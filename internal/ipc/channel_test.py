from __future__ import annotations

import asyncio
import json
from pathlib import Path

from internal.ipc.channel import IPCChannel


def test_send_and_receive(tmp_path: Path) -> None:
    async def run() -> None:
        socket_path = tmp_path / "ipc.sock"
        received = asyncio.Queue()

        async def handle_client(
            reader: asyncio.StreamReader,
            writer: asyncio.StreamWriter,
        ) -> None:
            request = json.loads(await reader.readline())
            await received.put(request)

            response = {
                "type": "response",
                "request_id": request["request_id"],
                "result": "success",
            }

            writer.write(
                json.dumps(response).encode("utf-8") + b"\n",
            )
            await writer.drain()

            writer.close()
            await writer.wait_closed()

        server = await asyncio.start_unix_server(
            handle_client,
            path=str(socket_path),
        )

        async with server:
            async with IPCChannel(
                asyncio.get_running_loop(),
                socket_path,
            ) as channel:
                request = {
                    "type": "request",
                    "request_id": "request-1",
                    "actor": "builder",
                    "action": "get_state",
                    "root": "/tmp/project",
                    "args": {"build_id": "build-1"},
                }

                await channel.send("request-1", request)

                received_request = await asyncio.wait_for(
                    received.get(),
                    timeout=1,
                )

                assert received_request == request

                messages = channel.recv("request-1")

                response = await asyncio.wait_for(
                    anext(messages),
                    timeout=1,
                )

                assert response == {
                    "type": "response",
                    "request_id": "request-1",
                    "result": "success",
                }

    asyncio.run(run())


def test_receive_routes_messages_by_request_id(
    tmp_path: Path,
) -> None:
    async def run() -> None:
        socket_path = tmp_path / "ipc.sock"

        async def handle_client(
            reader: asyncio.StreamReader,
            writer: asyncio.StreamWriter,
        ) -> None:
            first_request = json.loads(await reader.readline())
            second_request = json.loads(await reader.readline())

            assert first_request["request_id"] == "request-1"
            assert second_request["request_id"] == "request-2"

            messages = [
                {
                    "type": "event",
                    "request_id": "request-1",
                    "data": {"step": 1},
                },
                {
                    "type": "response",
                    "request_id": "request-2",
                    "data": {"result": 2},
                },
                {
                    "type": "event",
                    "request_id": "request-1",
                    "data": {"step": 3},
                },
            ]

            payload = b"".join(json.dumps(message).encode("utf-8") + b"\n" for message in messages)

            writer.write(payload)
            await writer.drain()

            writer.close()
            await writer.wait_closed()

        server = await asyncio.start_unix_server(
            handle_client,
            path=str(socket_path),
        )

        async with server:
            async with IPCChannel(
                asyncio.get_running_loop(),
                socket_path,
            ) as channel:
                await channel.send(
                    "request-1",
                    {
                        "type": "request",
                        "request_id": "request-1",
                        "args": {},
                    },
                )

                await channel.send(
                    "request-2",
                    {
                        "type": "request",
                        "request_id": "request-2",
                        "args": {},
                    },
                )

                request_1 = channel.recv("request-1")
                request_2 = channel.recv("request-2")

                first_message = await asyncio.wait_for(
                    anext(request_1),
                    timeout=1,
                )

                second_message = await asyncio.wait_for(
                    anext(request_2),
                    timeout=1,
                )

                third_message = await asyncio.wait_for(
                    anext(request_1),
                    timeout=1,
                )

                assert first_message["data"] == {"step": 1}
                assert second_message["data"] == {"result": 2}
                assert third_message["data"] == {"step": 3}

    asyncio.run(run())


def test_receive_handles_fragmented_jsonl_messages(
    tmp_path: Path,
) -> None:
    async def run() -> None:
        socket_path = tmp_path / "ipc.sock"

        message = {
            "type": "event",
            "request_id": "request-1",
            "data": {"content": "fragmented"},
        }
        payload = json.dumps(message).encode("utf-8") + b"\n"

        async def handle_client(
            reader: asyncio.StreamReader,
            writer: asyncio.StreamWriter,
        ) -> None:
            await reader.readline()

            writer.write(payload[:10])
            await writer.drain()

            await asyncio.sleep(0.05)

            writer.write(payload[10:])
            await writer.drain()

            writer.close()
            await writer.wait_closed()

        server = await asyncio.start_unix_server(
            handle_client,
            path=str(socket_path),
        )

        async with server:
            async with IPCChannel(
                asyncio.get_running_loop(),
                socket_path,
            ) as channel:
                await channel.send(
                    "request-1",
                    {
                        "type": "request",
                        "request_id": "request-1",
                        "args": {},
                    },
                )

                messages = channel.recv("request-1")

                received = await asyncio.wait_for(
                    anext(messages),
                    timeout=1,
                )

                assert received == message

    asyncio.run(run())
