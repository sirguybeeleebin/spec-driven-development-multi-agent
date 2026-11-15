from typing import Any, Protocol

from internal.models import Commands


class Factory(Protocol):
    def create_command_input(self, request: dict) -> dict: ...

    def create_command(self, request: dict) -> Any: ...


class IPCRouter:
    def __init__(
        self,
        *,
        task_factory: Factory,
        workflow_factory: Factory,
        task_section_factory: Factory,
    ) -> None:
        self._factories = {
            Commands.RUN_TASK: task_factory,
            Commands.RUN_WORKFLOW: workflow_factory,
            Commands.RUN_TASK_SECTION: task_section_factory,
        }

    def route(self, request: dict) -> dict:
        command_type = Commands(request["command"])
        factory = self._factories[command_type]

        command_input = factory.create_command_input(request)
        command = factory.create_command(request)

        return command.execute(**command_input)
