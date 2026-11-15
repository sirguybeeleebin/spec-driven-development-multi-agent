from __future__ import annotations

from collections.abc import AsyncIterator

import pytest

from internal.clients.task import TaskAddClient, TaskRunClient
from internal.models import Actors, TaskActions


class StubIPCClient:
    def __init__(self, messages: list[dict]) -> None:
        self.messages = messages
        self.calls: list[dict] = []

    async def execute(self, **kwargs) -> AsyncIterator[dict]:
        self.calls.append(kwargs)

        for message in self.messages:
            yield message


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("client_class", "method_arg", "expected_action", "expected_args"),
    [
        (
            TaskAddClient,
            "build-1",
            TaskActions.ADD,
            {"build_id": "build-1"},
        ),
        (
            TaskRunClient,
            "task-1",
            TaskActions.RUN,
            {"task_id": "task-1"},
        ),
    ],
)
async def test_task_client_sends_request(
    client_class,
    method_arg,
    expected_action,
    expected_args,
):
    messages = [
        {"type": "accepted"},
        {"type": "completed"},
    ]
    ipc_client = StubIPCClient(messages)
    client = client_class(ipc_client)

    result = [message async for message in client.execute(method_arg)]

    assert result == messages
    assert len(ipc_client.calls) == 1

    request = ipc_client.calls[0]

    assert request["actor"] == Actors.TASK
    assert request["action"] == expected_action
    assert request["args"] == expected_args
    assert isinstance(request["request_id"], str)
    assert request["request_id"]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("client_class", "method_arg"),
    [
        (TaskAddClient, "build-1"),
        (TaskRunClient, "task-1"),
    ],
)
async def test_task_client_generates_unique_request_ids(
    client_class,
    method_arg,
):
    ipc_client = StubIPCClient([])
    client = client_class(ipc_client)

    async for _ in client.execute(method_arg):
        pass

    async for _ in client.execute(method_arg):
        pass

    request_ids = [request["request_id"] for request in ipc_client.calls]

    assert len(request_ids) == 2
    assert len(set(request_ids)) == 2
