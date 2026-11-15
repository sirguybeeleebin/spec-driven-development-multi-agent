from __future__ import annotations

import asyncio
from pathlib import Path

from internal.models import (
    ExecutionActions,
    SpecificationActions,
    SystemActions,
    TaskActions,
    WorkflowActions,
)
from internal.models.ipc import Actors


class Context:
    __slots__ = (
        "_actor",
        "_action",
        "_root",
        "_args",
        "_queue",
    )

    def __init__(
        self,
        actor: Actors,
        action: SystemActions | TaskActions | WorkflowActions | ExecutionActions | SpecificationActions,
        root: Path,
        args: dict,
        queue: asyncio.Queue,
    ) -> None:
        self._actor = actor
        self._action = action
        self._root = root
        self._args = args
        self._queue = queue

    @property
    def actor(self) -> Actors:
        return self._actor

    @actor.setter
    def actor(self, value: Actors) -> None:
        self._actor = value

    @property
    def action(
        self,
    ) -> SystemActions | TaskActions | WorkflowActions | ExecutionActions | SpecificationActions:
        return self._action

    @action.setter
    def action(
        self,
        value: SystemActions | TaskActions | WorkflowActions | ExecutionActions | SpecificationActions,
    ) -> None:
        self._action = value

    @property
    def root(self) -> Path:
        return self._root

    @root.setter
    def root(self, value: Path) -> None:
        self._root = value

    @property
    def args(self) -> dict:
        return self._args

    @args.setter
    def args(self, value: dict) -> None:
        self._args = value

    @property
    def queue(self) -> asyncio.Queue:
        return self._queue

    @queue.setter
    def queue(self, value: asyncio.Queue) -> None:
        self._queue = value
