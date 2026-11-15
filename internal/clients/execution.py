from collections.abc import AsyncIterator
from typing import Protocol
from uuid import uuid4

from internal.models import Actors, ExecutionActions


class IPCClient(Protocol):
    async def execute(
        self,
        request_id: str,
        actor: Actors,
        action: ExecutionActions,
        args: dict,
    ) -> AsyncIterator[dict]: ...


class ExecutionCancelClient:
    def __init__(self, client: IPCClient) -> None:
        self._client = client

    async def execute(self, execution_id: str) -> AsyncIterator[dict]:
        async for message in self._client.execute(
            request_id=str(uuid4()),
            actor=Actors.EXECUTION,
            action=ExecutionActions.CANCEL,
            args={"execution_id": execution_id},
        ):
            yield message


class ExecutionListClient:
    def __init__(self, client: IPCClient) -> None:
        self._client = client

    async def execute(self) -> AsyncIterator[dict]:
        async for message in self._client.execute(
            request_id=str(uuid4()),
            actor=Actors.EXECUTION,
            action=ExecutionActions.LIST,
            args={},
        ):
            yield message
