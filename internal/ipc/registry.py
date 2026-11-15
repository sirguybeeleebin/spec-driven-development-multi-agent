from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Protocol

from internal.models import (
    ExecutionActions,
    SpecificationActions,
    SystemActions,
    TaskActions,
    WorkflowActions,
)
from internal.models.ipc import Actors


class ExecutionManager(Protocol):
    def register(
        self,
        actor: str,
        action: str,
        execution_id: str,
        task: asyncio.Task[dict],
    ) -> None: ...

    def cancel(self, execution_id: str) -> None: ...

    def list(self) -> list[dict[str, str]]: ...

    def remove(self, execution_id: str) -> None: ...


class Context(Protocol):
    @property
    def actor(self) -> Actors: ...

    @property
    def action(
        self,
    ) -> SystemActions | TaskActions | WorkflowActions | ExecutionActions | SpecificationActions: ...

    @property
    def root(self) -> Path: ...

    @property
    def args(self) -> dict: ...

    @property
    def queue(self) -> asyncio.Queue: ...

    @property
    def execution_manager(self) -> ExecutionManager: ...


class Command(Protocol):
    async def execute(self, data: dict) -> dict: ...


class Factory(Protocol):
    def create(
        self,
        ctx: Context,
    ) -> tuple[Command, dict]: ...


class IPCRegistry:
    def __init__(self) -> None:
        self._factories: dict[tuple[Actors, str], Factory] = {}

    def register(
        self,
        actor: Actors,
        action: (SystemActions | TaskActions | WorkflowActions | ExecutionActions | SpecificationActions),
        factory: Factory,
    ) -> None:
        self._factories[(actor, action.value)] = factory

    def create(
        self,
        ctx: Context,
    ) -> tuple[Command, dict]:
        actor = Actors(ctx.actor)
        action = ctx.action

        factory = self._factories[(actor, action.value)]

        return factory.create(ctx)
