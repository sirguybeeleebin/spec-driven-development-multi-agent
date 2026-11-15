from __future__ import annotations

import asyncio
from typing import Protocol

from internal.models.ipc import Actions, Actors


class Command(Protocol):
    async def execute(self, args: dict) -> dict: ...


class Factory(Protocol):
    def create(
        self,
        request: dict,
        queue: asyncio.Queue,
    ) -> tuple[Command, dict]: ...


class IPCRegistry:
    def __init__(self) -> None:
        self._factories: dict[tuple[Actors, Actions], Factory] = {}

    def register(
        self,
        actor: Actors,
        action: Actions,
        factory: Factory,
    ) -> None:
        self._factories[(actor, action)] = factory

    def create(
        self,
        request: dict,
        queue: asyncio.Queue,
    ) -> tuple[Command, dict]:
        actor = Actors(request["actor"])
        action = Actions(request["action"])
        factory = self._factories[(actor, action)]
        return factory.create(request, queue)
