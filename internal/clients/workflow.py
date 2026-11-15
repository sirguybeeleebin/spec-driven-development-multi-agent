from collections.abc import AsyncIterator
from typing import Protocol
from uuid import uuid4

from internal.models import Actors, WorkflowActions


class IPCClient(Protocol):
    async def execute(
        self,
        request_id: str,
        actor: Actors,
        action: WorkflowActions,
        args: dict,
    ) -> AsyncIterator[dict]: ...


class WorkflowRunClient:
    def __init__(self, client: IPCClient) -> None:
        self._client = client

    async def execute(self, workflow_id: str) -> AsyncIterator[dict]:
        async for message in self._client.execute(
            request_id=str(uuid4()),
            actor=Actors.WORKFLOW,
            action=WorkflowActions.RUN,
            args={"workflow_id": workflow_id},
        ):
            yield message
