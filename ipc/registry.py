from __future__ import annotations

import asyncio
from collections.abc import Callable
from pathlib import Path
from typing import Protocol

from models import (
    ExecutionActions,
    SystemActions,
    SystemDesignActions,
    TaskActions,
    TaskGraphActions,
)
from models.ipc import Actors


class Context(Protocol):
    @property
    def actor(self) -> Actors: ...

    @property
    def action(
        self,
    ) -> SystemActions | TaskActions | TaskGraphActions | ExecutionActions | SystemDesignActions: ...

    @property
    def root(self) -> Path: ...

    @property
    def args(self) -> dict: ...

    @property
    def queue(self) -> asyncio.Queue: ...


class Command(Protocol):
    async def execute(self, data: dict) -> dict: ...


CommandHandler = Callable[[Context], tuple[Command, dict]]


class IPCRegistry:
    def __init__(self) -> None:
        self._handlers: dict[
            tuple[
                Actors,
                (SystemActions | TaskActions | TaskGraphActions | ExecutionActions | SystemDesignActions),
            ],
            CommandHandler,
        ] = {}

    def register(
        self,
        actor: Actors,
        action: (SystemActions | TaskActions | TaskGraphActions | ExecutionActions | SystemDesignActions),
        command: CommandHandler,
    ) -> None:
        self._handlers[(actor, action)] = command

    def create(self, ctx: Context) -> tuple[Command, dict]:
        handler = self._handlers[(ctx.actor, ctx.action)]
        return handler(ctx)
