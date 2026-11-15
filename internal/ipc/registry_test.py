from __future__ import annotations

import asyncio

import pytest

from internal.ipc.registry import IPCRegistry
from internal.models.ipc import Actions, Actors


class TestCommand:
    async def execute(self, args: dict) -> dict:
        return {"status": "success", **args}


class TestFactory:
    def __init__(self) -> None:
        self.request: dict | None = None
        self.queue: asyncio.Queue | None = None

    def create(
        self,
        request: dict,
        queue: asyncio.Queue,
    ) -> tuple[TestCommand, dict]:
        self.request = request
        self.queue = queue
        return TestCommand(), request["args"]


@pytest.fixture
def registry() -> IPCRegistry:
    return IPCRegistry()


@pytest.fixture
def ipc_request() -> dict:
    return {
        "actor": Actors.BUILDER.value,
        "action": Actions.MESSAGE.value,
        "root": "/tmp/project",
        "args": {"task_id": "001"},
    }


def test_registers_factory(registry: IPCRegistry) -> None:
    factory = TestFactory()

    registry.register(
        Actors.BUILDER,
        Actions.MESSAGE,
        factory,
    )

    assert registry._factories[(Actors.BUILDER, Actions.MESSAGE)] is factory


def test_creates_command_and_args(
    registry: IPCRegistry,
    ipc_request: dict,
) -> None:
    factory = TestFactory()
    queue = asyncio.Queue()

    registry.register(
        Actors.BUILDER,
        Actions.MESSAGE,
        factory,
    )

    command, args = registry.create(ipc_request, queue)

    assert isinstance(command, TestCommand)
    assert args == ipc_request["args"]
    assert factory.request is ipc_request
    assert factory.queue is queue


def test_overwrites_registered_factory(
    registry: IPCRegistry,
    ipc_request: dict,
) -> None:
    first_factory = TestFactory()
    second_factory = TestFactory()
    queue = asyncio.Queue()

    registry.register(
        Actors.BUILDER,
        Actions.MESSAGE,
        first_factory,
    )
    registry.register(
        Actors.BUILDER,
        Actions.MESSAGE,
        second_factory,
    )

    command, args = registry.create(ipc_request, queue)

    assert isinstance(command, TestCommand)
    assert args == ipc_request["args"]
    assert first_factory.request is None
    assert second_factory.request is ipc_request
    assert second_factory.queue is queue


def test_raises_for_unknown_actor(
    registry: IPCRegistry,
    ipc_request: dict,
) -> None:
    ipc_request["actor"] = "unknown"

    with pytest.raises(ValueError):
        registry.create(ipc_request, asyncio.Queue())


def test_raises_for_unknown_action(
    registry: IPCRegistry,
    ipc_request: dict,
) -> None:
    ipc_request["action"] = "unknown"

    with pytest.raises(ValueError):
        registry.create(ipc_request, asyncio.Queue())


def test_raises_for_unregistered_factory(
    registry: IPCRegistry,
    ipc_request: dict,
) -> None:
    with pytest.raises(KeyError):
        registry.create(ipc_request, asyncio.Queue())


@pytest.mark.parametrize(
    "field",
    [
        "actor",
        "action",
    ],
)
def test_raises_when_request_field_is_missing(
    registry: IPCRegistry,
    ipc_request: dict,
    field: str,
) -> None:
    del ipc_request[field]

    with pytest.raises(KeyError):
        registry.create(ipc_request, asyncio.Queue())


def test_passes_same_queue_to_factory(
    registry: IPCRegistry,
    ipc_request: dict,
) -> None:
    factory = TestFactory()
    queue = asyncio.Queue()

    registry.register(
        Actors.BUILDER,
        Actions.MESSAGE,
        factory,
    )

    registry.create(ipc_request, queue)

    assert factory.queue is queue


@pytest.mark.asyncio
async def test_supports_async_command(
    registry: IPCRegistry,
    ipc_request: dict,
) -> None:
    factory = TestFactory()

    registry.register(
        Actors.BUILDER,
        Actions.MESSAGE,
        factory,
    )

    command, args = registry.create(
        ipc_request,
        asyncio.Queue(),
    )

    result = await command.execute(args)

    assert result == {
        "status": "success",
        "task_id": "001",
    }
