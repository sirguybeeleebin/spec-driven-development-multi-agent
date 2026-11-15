from __future__ import annotations

from asyncio import StreamWriter
from typing import Protocol


class Command(Protocol):
    async def execute(self, inputs: dict) -> dict: ...


class Factory(Protocol):
    def create_components(
        self,
        args: dict,
        writer: StreamWriter,
    ) -> Command: ...

    def create_inputs(self, args: dict) -> dict: ...


class IPCRouter:
    def __init__(self) -> None:
        self._factories: dict[tuple[str, str], Factory] = {}

    def register(
        self,
        actor: str,
        action: str,
        factory: Factory,
    ) -> None:
        self._factories[(actor, action)] = factory

    def route(
        self,
        data: dict,
        writer: StreamWriter,
    ) -> tuple[Command, dict]:
        factory = self._factories[(data["actor"], data["action"])]

        args = {argument["key"]: argument["value"] for argument in data["args"]}

        command = factory.create_components(args, writer)
        inputs = factory.create_inputs(args)

        return command, inputs
