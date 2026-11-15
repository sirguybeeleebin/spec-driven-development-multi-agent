from collections.abc import AsyncIterator
from typing import Protocol
from uuid import uuid4

from internal.models import Actors, SystemActions


class IPCClient(Protocol):
    async def execute(
        self,
        request_id: str,
        actor: Actors,
        action: SystemActions,
        args: dict,
    ) -> AsyncIterator[dict]: ...


class SystemCheckClient:
    def __init__(self, client: IPCClient) -> None:
        self._client = client

    async def execute(self) -> AsyncIterator[dict]:
        async for message in self._client.execute(
            request_id=str(uuid4()),
            actor=Actors.SYSTEM,
            action=SystemActions.CHECK,
            args={},
        ):
            yield message
