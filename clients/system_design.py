from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Protocol
from uuid import uuid4

from models import (
    Actors,
    ComponentTypes,
    SystemDesignActions,
)


class IPCClient(Protocol):
    async def execute(
        self,
        request_id: str,
        actor: Actors,
        action: SystemDesignActions,
        args: dict,
    ) -> AsyncIterator[dict]: ...


class SystemDesignGetStateClient:
    def __init__(
        self,
        client: IPCClient,
    ) -> None:
        self._client = client

    async def execute(
        self,
        specification_id: str,
    ) -> AsyncIterator[dict]:
        async for message in self._client.execute(
            request_id=str(uuid4()),
            actor=Actors.SYSTEM_DESIGNER,
            action=SystemDesignActions.GET_STATE,
            args={
                "specification_id": specification_id,
            },
        ):
            yield message


class SystemDesignGetComponentClient:
    def __init__(
        self,
        client: IPCClient,
    ) -> None:
        self._client = client

    async def execute(
        self,
        specification_id: str,
        component_id: str,
    ) -> AsyncIterator[dict]:
        async for message in self._client.execute(
            request_id=str(uuid4()),
            actor=Actors.SYSTEM_DESIGNER,
            action=SystemDesignActions.GET_COMPONENT,
            args={
                "specification_id": specification_id,
                "component_id": component_id,
            },
        ):
            yield message


class SystemDesignGetParentComponentClient:
    def __init__(
        self,
        client: IPCClient,
    ) -> None:
        self._client = client

    async def execute(
        self,
        specification_id: str,
        component_id: str,
    ) -> AsyncIterator[dict]:
        async for message in self._client.execute(
            request_id=str(uuid4()),
            actor=Actors.SYSTEM_DESIGNER,
            action=SystemDesignActions.GET_PARENT_COMPONENT,
            args={
                "specification_id": specification_id,
                "component_id": component_id,
            },
        ):
            yield message


class SystemDesignAddComponentClient:
    def __init__(
        self,
        client: IPCClient,
    ) -> None:
        self._client = client

    async def execute(
        self,
        specification_id: str,
        parent_component_id: str,
        component_id: str,
        component_type: ComponentTypes,
        name: str,
    ) -> AsyncIterator[dict]:
        async for message in self._client.execute(
            request_id=str(uuid4()),
            actor=Actors.SYSTEM_DESIGNER,
            action=SystemDesignActions.ADD_COMPONENT,
            args={
                "specification_id": specification_id,
                "parent_component_id": parent_component_id,
                "component_id": component_id,
                "component_type": component_type,
                "name": name,
            },
        ):
            yield message


class SystemDesignDeleteComponentClient:
    def __init__(
        self,
        client: IPCClient,
    ) -> None:
        self._client = client

    async def execute(
        self,
        specification_id: str,
        component_id: str,
    ) -> AsyncIterator[dict]:
        async for message in self._client.execute(
            request_id=str(uuid4()),
            actor=Actors.SYSTEM_DESIGNER,
            action=SystemDesignActions.DELETE_COMPONENT,
            args={
                "specification_id": specification_id,
                "component_id": component_id,
            },
        ):
            yield message


class SystemDesignUpdateComponentClient:
    def __init__(
        self,
        client: IPCClient,
    ) -> None:
        self._client = client

    async def execute(
        self,
        specification_id: str,
        component_id: str,
        value: dict,
    ) -> AsyncIterator[dict]:
        async for message in self._client.execute(
            request_id=str(uuid4()),
            actor=Actors.SYSTEM_DESIGNER,
            action=SystemDesignActions.UPDATE_COMPONENT,
            args={
                "specification_id": specification_id,
                "component_id": component_id,
                "value": value,
            },
        ):
            yield message


class SystemDesignApproveComponentClient:
    def __init__(
        self,
        client: IPCClient,
    ) -> None:
        self._client = client

    async def execute(
        self,
        specification_id: str,
        component_id: str,
    ) -> AsyncIterator[dict]:
        async for message in self._client.execute(
            request_id=str(uuid4()),
            actor=Actors.SYSTEM_DESIGNER,
            action=SystemDesignActions.APPROVE_COMPONENT,
            args={
                "specification_id": specification_id,
                "component_id": component_id,
            },
        ):
            yield message


class SystemDesignSendMessageClient:
    def __init__(
        self,
        client: IPCClient,
    ) -> None:
        self._client = client

    async def execute(
        self,
        specification_id: str,
        component_id: str,
        message: str,
    ) -> AsyncIterator[dict]:
        async for response in self._client.execute(
            request_id=str(uuid4()),
            actor=Actors.SYSTEM_DESIGNER,
            action=SystemDesignActions.SEND_MESSAGE,
            args={
                "specification_id": specification_id,
                "component_id": component_id,
                "message": message,
            },
        ):
            yield response


class SystemDesignPreviewClient:
    def __init__(
        self,
        client: IPCClient,
    ) -> None:
        self._client = client

    async def execute(
        self,
        specification_id: str,
    ) -> AsyncIterator[dict]:
        async for message in self._client.execute(
            request_id=str(uuid4()),
            actor=Actors.SYSTEM_DESIGNER,
            action=SystemDesignActions.PREVIEW,
            args={
                "specification_id": specification_id,
            },
        ):
            yield message


class SystemDesignSaveClient:
    def __init__(
        self,
        client: IPCClient,
    ) -> None:
        self._client = client

    async def execute(
        self,
        specification_id: str,
    ) -> AsyncIterator[dict]:
        async for message in self._client.execute(
            request_id=str(uuid4()),
            actor=Actors.SYSTEM_DESIGNER,
            action=SystemDesignActions.SAVE,
            args={
                "specification_id": specification_id,
            },
        ):
            yield message
