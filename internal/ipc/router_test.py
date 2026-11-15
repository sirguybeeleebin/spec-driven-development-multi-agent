from __future__ import annotations

from asyncio import StreamWriter

import pytest

from internal.ipc.router import IPCRouter
from internal.models import Actions, Actors


class TestCommand:
    async def execute(self, inputs: dict) -> dict:
        return inputs


class TestFactory:
    def __init__(self) -> None:
        self.command = TestCommand()
        self.components_args = None
        self.components_writer = None
        self.inputs_args = None

    def create_components(
        self,
        args: dict,
        writer: StreamWriter,
    ) -> TestCommand:
        self.components_args = args
        self.components_writer = writer

        return self.command

    def create_inputs(self, args: dict) -> dict:
        self.inputs_args = args

        return {key: value for key, value in args.items() if key != "root"}


def test_route_returns_command_and_inputs() -> None:
    router = IPCRouter()
    factory = TestFactory()
    writer = object()

    router.register(
        Actors.TASK,
        Actions.RUN,
        factory,
    )

    data = {
        "actor": Actors.TASK.value,
        "action": Actions.RUN.value,
        "args": [
            {"key": "root", "value": "/project"},
            {"key": "task_id", "value": "001_example"},
        ],
    }

    command, inputs = router.route(data, writer)

    expected_args = {
        "root": "/project",
        "task_id": "001_example",
    }

    assert command is factory.command
    assert inputs == {"task_id": "001_example"}

    assert factory.components_args == expected_args
    assert factory.inputs_args == expected_args
    assert factory.components_writer is writer

    assert factory.components_args is factory.inputs_args
    assert factory.components_args is not data["args"]


def test_route_uses_actor_and_action_to_select_factory() -> None:
    router = IPCRouter()
    task_factory = TestFactory()
    workflow_factory = TestFactory()

    router.register(
        Actors.TASK,
        Actions.RUN,
        task_factory,
    )
    router.register(
        Actors.WORKFLOW,
        Actions.RUN,
        workflow_factory,
    )

    data = {
        "actor": Actors.WORKFLOW.value,
        "action": Actions.RUN.value,
        "args": [
            {"key": "root", "value": "/project"},
            {"key": "workflow_id", "value": "001_example"},
        ],
    }

    command, _ = router.route(data, object())

    assert command is workflow_factory.command
    assert task_factory.components_args is None


def test_register_replaces_factory_for_same_actor_and_action() -> None:
    router = IPCRouter()
    first_factory = TestFactory()
    second_factory = TestFactory()

    router.register(
        Actors.TASK,
        Actions.RUN,
        first_factory,
    )
    router.register(
        Actors.TASK,
        Actions.RUN,
        second_factory,
    )

    data = {
        "actor": Actors.TASK.value,
        "action": Actions.RUN.value,
        "args": [
            {"key": "root", "value": "/project"},
            {"key": "task_id", "value": "001_example"},
        ],
    }

    command, _ = router.route(data, object())

    assert command is second_factory.command
    assert first_factory.components_args is None


def test_route_raises_key_error_when_factory_is_not_registered() -> None:
    router = IPCRouter()

    data = {
        "actor": Actors.TASK.value,
        "action": Actions.RUN.value,
        "args": [],
    }

    with pytest.raises(KeyError):
        router.route(data, object())


def test_route_converts_empty_args_to_empty_dict() -> None:
    router = IPCRouter()
    factory = TestFactory()

    router.register(
        Actors.TASK,
        Actions.RUN,
        factory,
    )

    data = {
        "actor": Actors.TASK.value,
        "action": Actions.RUN.value,
        "args": [],
    }

    command, inputs = router.route(data, object())

    assert command is factory.command
    assert factory.components_args == {}
    assert factory.inputs_args == {}
    assert inputs == {}


def test_route_converts_args_with_multiple_values() -> None:
    router = IPCRouter()
    factory = TestFactory()

    router.register(
        Actors.TASK,
        Actions.RUN,
        factory,
    )

    data = {
        "actor": Actors.TASK.value,
        "action": Actions.RUN.value,
        "args": [
            {"key": "root", "value": "/project"},
            {"key": "task_id", "value": "001_example"},
            {"key": "execution_id", "value": "execution-123"},
        ],
    }

    router.route(data, object())

    assert factory.components_args == {
        "root": "/project",
        "task_id": "001_example",
        "execution_id": "execution-123",
    }
