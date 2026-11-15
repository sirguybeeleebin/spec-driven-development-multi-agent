from unittest.mock import MagicMock, call

import pytest

from internal.ipc import IPCRouter
from internal.models import Commands


@pytest.fixture
def router_components() -> tuple[IPCRouter, dict]:
    task_factory = MagicMock()
    workflow_factory = MagicMock()
    task_section_factory = MagicMock()

    factories = {
        Commands.RUN_TASK: task_factory,
        Commands.RUN_WORKFLOW: workflow_factory,
        Commands.RUN_TASK_SECTION: task_section_factory,
    }

    commands = {
        Commands.RUN_TASK: {"status": "TASK"},
        Commands.RUN_WORKFLOW: {"status": "WORKFLOW"},
        Commands.RUN_TASK_SECTION: {"status": "TASK_SECTION"},
    }

    for command_type, factory in factories.items():
        command = MagicMock()
        command.execute.return_value = commands[command_type]
        factory.create_command.return_value = command
        factory.create_command_input.return_value = {
            "command": command_type.value,
        }

    router = IPCRouter(
        task_factory=task_factory,
        workflow_factory=workflow_factory,
        task_section_factory=task_section_factory,
    )

    return router, {
        "factories": factories,
        "commands": commands,
    }


@pytest.mark.parametrize(
    ("command_type", "expected_result"),
    [
        (Commands.RUN_TASK, {"status": "TASK"}),
        (Commands.RUN_WORKFLOW, {"status": "WORKFLOW"}),
        (Commands.RUN_TASK_SECTION, {"status": "TASK_SECTION"}),
    ],
)
def test_route_uses_correct_factory(
    router_components: tuple[IPCRouter, dict],
    command_type: Commands,
    expected_result: dict,
) -> None:
    router, context = router_components
    request = {"command": command_type.value, "root": "/project"}

    result = router.route(request)

    factory = context["factories"][command_type]
    factory.create_command_input.assert_called_once_with(request)
    factory.create_command.assert_called_once_with(request)
    assert result == expected_result


def test_route_passes_request_to_factory(
    router_components: tuple[IPCRouter, dict],
) -> None:
    router, context = router_components
    request = {
        "command": Commands.RUN_TASK.value,
        "root": "/project",
        "args": {"task_id": "001"},
    }

    router.route(request)

    factory = context["factories"][Commands.RUN_TASK]

    factory.create_command_input.assert_called_once_with(request)
    factory.create_command.assert_called_once_with(request)


def test_route_executes_command_with_factory_input(
    router_components: tuple[IPCRouter, dict],
) -> None:
    router, context = router_components
    request = {"command": Commands.RUN_TASK.value}
    command_input = {
        "task_id": "001",
        "section": "task",
        "item_id": 0,
        "action": "START",
        "comment": "",
        "content": "",
    }

    factory = context["factories"][Commands.RUN_TASK]
    factory.create_command_input.return_value = command_input

    router.route(request)

    command = factory.create_command.return_value
    command.execute.assert_called_once_with(**command_input)


def test_route_creates_command_input_before_command(
    router_components: tuple[IPCRouter, dict],
) -> None:
    router, context = router_components
    request = {"command": Commands.RUN_TASK.value}

    router.route(request)

    factory = context["factories"][Commands.RUN_TASK]

    assert factory.method_calls == [
        call.create_command_input(request),
        call.create_command(request),
    ]


def test_route_returns_command_execution_result(
    router_components: tuple[IPCRouter, dict],
) -> None:
    router, context = router_components
    expected_result = {"status": "COMPLETED"}

    factory = context["factories"][Commands.RUN_TASK]
    factory.create_command.return_value.execute.return_value = expected_result

    result = router.route({"command": Commands.RUN_TASK.value})

    assert result == expected_result


def test_route_raises_value_error_for_unknown_command(
    router_components: tuple[IPCRouter, dict],
) -> None:
    router, context = router_components
    request = {"command": "UNKNOWN"}

    with pytest.raises(ValueError):
        router.route(request)

    for factory in context["factories"].values():
        factory.create_command_input.assert_not_called()
        factory.create_command.assert_not_called()


def test_route_raises_key_error_when_command_is_missing(
    router_components: tuple[IPCRouter, dict],
) -> None:
    router, context = router_components

    with pytest.raises(KeyError):
        router.route({})

    for factory in context["factories"].values():
        factory.create_command_input.assert_not_called()
        factory.create_command.assert_not_called()
