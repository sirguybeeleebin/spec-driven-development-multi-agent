from __future__ import annotations

from collections.abc import AsyncIterator
from pathlib import Path
from typing import Protocol

from internal.models import (
    Actors,
    ExecutionActions,
    MessageTypes,
    SpecificationActions,
    SystemActions,
    TaskActions,
    WorkflowActions,
)


class IPCChannel(Protocol):
    async def send(self, request_id: str, message: dict) -> None: ...

    def recv(self, request_id: str) -> AsyncIterator[dict]: ...


class IPCClient:
    def __init__(
        self,
        channel: IPCChannel,
        root: Path,
    ) -> None:
        self.channel = channel
        self.root = root

    async def execute(
        self,
        request_id: str,
        actor: Actors,
        action: (SystemActions | TaskActions | WorkflowActions | ExecutionActions | SpecificationActions),
        args: dict,
    ) -> AsyncIterator[dict]:
        message = {
            "type": MessageTypes.REQUEST,
            "request_id": request_id,
            "actor": actor,
            "action": action,
            "root": str(self.root),
            "args": args,
        }

        await self.channel.send(request_id, message)

        async for response in self.channel.recv(request_id):
            match response["type"]:
                case MessageTypes.EVENT:
                    yield response

                case MessageTypes.RESPONSE:
                    yield response
                    return

                case MessageTypes.ERROR:
                    yield response
                    return
