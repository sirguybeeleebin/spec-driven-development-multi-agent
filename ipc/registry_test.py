from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

import pytest

from ipc.registry import IPCRegistry
from models import Actors, SystemActions


class StubContext:
    def __init__(
        self,
        actor: Actors,
        action: Any,
    ) -> None:
        self._actor = actor
        self._action = action
        self._root = Path("/workspace")
        self._args = {"name": "User Management"}
        self._queue: asyncio.Queue = asyncio.Queue()

    @property
    def actor(self) -> Actors:
        return self._actor

    @property
    def action(self) -> Any:
        return self._action

    @property
    def root(self) -> Path:
        return self._root

    @property
    def args(self) -> dict:
        return self._args

    @property
    def queue(self) -> asyncio.Queue:
        return self._queue


class StubCommand:
    async def execute(self, data: dict) -> dict:
        return data


def test_init_creates_empty_registry() -> None:
    registry = IPCRegistry()

    assert registry._handlers == {}


def test_register_stores_handler() -> None:
    registry = IPCRegistry()
    command = StubCommand()
    data = {"result": "created"}
    received_context = None

    def handler(ctx: StubContext) -> tuple[StubCommand, dict]:
        nonlocal received_context
        received_context = ctx
        return command, data

    registry.register(
        Actors.SYSTEM,
        SystemActions.CHECK,
        handler,
    )

    assert registry._handlers == {
        (Actors.SYSTEM, SystemActions.CHECK): handler,
    }


def test_register_replaces_handler_for_same_actor_and_action() -> None:
    registry = IPCRegistry()

    def first_handler(ctx: StubContext) -> tuple[StubCommand, dict]:
        return StubCommand(), {}

    def second_handler(ctx: StubContext) -> tuple[StubCommand, dict]:
        return StubCommand(), {}

    registry.register(
        Actors.SYSTEM,
        SystemActions.CHECK,
        first_handler,
    )
    registry.register(
        Actors.SYSTEM,
        SystemActions.CHECK,
        second_handler,
    )

    assert registry._handlers[(Actors.SYSTEM, SystemActions.CHECK)] is second_handler


def test_register_keeps_handlers_for_different_actors() -> None:
    registry = IPCRegistry()

    def system_handler(ctx: StubContext) -> tuple[StubCommand, dict]:
        return StubCommand(), {}

    def task_handler(ctx: StubContext) -> tuple[StubCommand, dict]:
        return StubCommand(), {}

    registry.register(
        Actors.SYSTEM,
        SystemActions.CHECK,
        system_handler,
    )
    registry.register(
        Actors.TASK,
        SystemActions.CHECK,
        task_handler,
    )

    assert registry._handlers[(Actors.SYSTEM, SystemActions.CHECK)] is system_handler
    assert registry._handlers[(Actors.TASK, SystemActions.CHECK)] is task_handler


def test_create_returns_command_and_data() -> None:
    registry = IPCRegistry()
    command = StubCommand()
    data = {"result": "created"}

    def handler(ctx: StubContext) -> tuple[StubCommand, dict]:
        return command, data

    ctx = StubContext(
        Actors.SYSTEM,
        SystemActions.CHECK,
    )

    registry.register(
        Actors.SYSTEM,
        SystemActions.CHECK,
        handler,
    )

    result_command, result_data = registry.create(ctx)

    assert result_command is command
    assert result_data is data


def test_create_passes_context_to_handler() -> None:
    registry = IPCRegistry()
    received_context = None

    def handler(ctx: StubContext) -> tuple[StubCommand, dict]:
        nonlocal received_context
        received_context = ctx
        return StubCommand(), {}

    ctx = StubContext(
        Actors.SYSTEM,
        SystemActions.CHECK,
    )

    registry.register(
        Actors.SYSTEM,
        SystemActions.CHECK,
        handler,
    )

    registry.create(ctx)

    assert received_context is ctx


def test_create_uses_context_actor_and_action() -> None:
    registry = IPCRegistry()
    system_context = None
    task_context = None

    def system_handler(ctx: StubContext) -> tuple[StubCommand, dict]:
        nonlocal system_context
        system_context = ctx
        return StubCommand(), {}

    def task_handler(ctx: StubContext) -> tuple[StubCommand, dict]:
        nonlocal task_context
        task_context = ctx
        return StubCommand(), {}

    registry.register(
        Actors.SYSTEM,
        SystemActions.CHECK,
        system_handler,
    )
    registry.register(
        Actors.TASK,
        SystemActions.CHECK,
        task_handler,
    )

    ctx = StubContext(
        Actors.TASK,
        SystemActions.CHECK,
    )

    registry.create(ctx)

    assert task_context is ctx
    assert system_context is None


def test_create_uses_enum_actor_without_conversion() -> None:
    registry = IPCRegistry()
    received_context = None

    def handler(ctx: StubContext) -> tuple[StubCommand, dict]:
        nonlocal received_context
        received_context = ctx
        return StubCommand(), {}

    registry.register(
        Actors.SYSTEM,
        SystemActions.CHECK,
        handler,
    )

    ctx = StubContext(
        Actors.SYSTEM,
        SystemActions.CHECK,
    )

    registry.create(ctx)

    assert received_context is ctx


def test_create_raises_when_handler_is_not_registered() -> None:
    registry = IPCRegistry()
    ctx = StubContext(
        Actors.SYSTEM,
        SystemActions.CHECK,
    )

    with pytest.raises(KeyError):
        registry.create(ctx)
