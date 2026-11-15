from collections.abc import AsyncIterator
from typing import Protocol
from uuid import uuid4

from models import Actors, TaskActions


class IPCClient(Protocol):
    async def execute(
        self,
        request_id: str,
        actor: Actors,
        action: TaskActions,
        args: dict,
    ) -> AsyncIterator[dict]: ...


class TaskAddClient:
    def __init__(self, client: IPCClient) -> None:
        self._client = client

    async def execute(self, specification_id: str) -> AsyncIterator[dict]:
        async for message in self._client.execute(
            request_id=str(uuid4()),
            actor=Actors.TASK,
            action=TaskActions.ADD,
            args={"specification_id": specification_id},
        ):
            yield message


class TaskRunClient:
    def __init__(self, client: IPCClient) -> None:
        self._client = client

    async def execute(self, task_id: str) -> AsyncIterator[dict]:
        async for message in self._client.execute(
            request_id=str(uuid4()),
            actor=Actors.TASK,
            action=TaskActions.RUN,
            args={"task_id": task_id},
        ):
            yield message
