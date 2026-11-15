from collections.abc import AsyncIterator
from typing import Protocol
from uuid import uuid4

from internal.models import Actors, SpecificationActions


class IPCClient(Protocol):
    async def execute(
        self,
        request_id: str,
        actor: Actors,
        action: SpecificationActions,
        args: dict,
    ) -> AsyncIterator[dict]: ...


class SpecificationListClient:
    def __init__(self, client: IPCClient) -> None:
        self._client = client

    async def execute(self) -> AsyncIterator[dict]:
        async for message in self._client.execute(
            request_id=str(uuid4()),
            actor=Actors.SPECIFICATION,
            action=SpecificationActions.LIST,
            args={},
        ):
            yield message


class SpecificationGetClient:
    def __init__(self, client: IPCClient) -> None:
        self._client = client

    async def execute(
        self,
        specification_id: str,
    ) -> AsyncIterator[dict]:
        async for message in self._client.execute(
            request_id=str(uuid4()),
            actor=Actors.SPECIFICATION,
            action=SpecificationActions.GET,
            args={"specification_id": specification_id},
        ):
            yield message


class SpecificationDeleteClient:
    def __init__(self, client: IPCClient) -> None:
        self._client = client

    async def execute(
        self,
        specification_id: str,
    ) -> AsyncIterator[dict]:
        async for message in self._client.execute(
            request_id=str(uuid4()),
            actor=Actors.SPECIFICATION,
            action=SpecificationActions.DELETE,
            args={"specification_id": specification_id},
        ):
            yield message


class SpecificationGetStateClient:
    def __init__(self, client: IPCClient) -> None:
        self._client = client

    async def execute(
        self,
        specification_id: str,
    ) -> AsyncIterator[dict]:
        async for message in self._client.execute(
            request_id=str(uuid4()),
            actor=Actors.SPECIFICATION,
            action=SpecificationActions.GET_STATE,
            args={"specification_id": specification_id},
        ):
            yield message


class SpecificationSelectNodeClient:
    def __init__(self, client: IPCClient) -> None:
        self._client = client

    async def execute(
        self,
        specification_id: str,
        node_id: str,
    ) -> AsyncIterator[dict]:
        async for message in self._client.execute(
            request_id=str(uuid4()),
            actor=Actors.SPECIFICATION,
            action=SpecificationActions.SELECT_NODE,
            args={
                "specification_id": specification_id,
                "node_id": node_id,
            },
        ):
            yield message


class SpecificationGetNodeClient:
    def __init__(self, client: IPCClient) -> None:
        self._client = client

    async def execute(
        self,
        specification_id: str,
        node_id: str,
    ) -> AsyncIterator[dict]:
        async for message in self._client.execute(
            request_id=str(uuid4()),
            actor=Actors.SPECIFICATION,
            action=SpecificationActions.GET_NODE,
            args={
                "specification_id": specification_id,
                "node_id": node_id,
            },
        ):
            yield message


class SpecificationAddNodeClient:
    def __init__(self, client: IPCClient) -> None:
        self._client = client

    async def execute(
        self,
        specification_id: str,
        parent_id: str,
        component_type: str,
        name: str,
    ) -> AsyncIterator[dict]:
        async for message in self._client.execute(
            request_id=str(uuid4()),
            actor=Actors.SPECIFICATION,
            action=SpecificationActions.ADD_NODE,
            args={
                "specification_id": specification_id,
                "parent_id": parent_id,
                "component_type": component_type,
                "name": name,
            },
        ):
            yield message


class SpecificationDeleteNodeClient:
    def __init__(self, client: IPCClient) -> None:
        self._client = client

    async def execute(
        self,
        specification_id: str,
        node_id: str,
    ) -> AsyncIterator[dict]:
        async for message in self._client.execute(
            request_id=str(uuid4()),
            actor=Actors.SPECIFICATION,
            action=SpecificationActions.DELETE_NODE,
            args={
                "specification_id": specification_id,
                "node_id": node_id,
            },
        ):
            yield message


class SpecificationUpdateLeafClient:
    def __init__(self, client: IPCClient) -> None:
        self._client = client

    async def execute(
        self,
        specification_id: str,
        node_id: str,
        value: dict,
    ) -> AsyncIterator[dict]:
        async for message in self._client.execute(
            request_id=str(uuid4()),
            actor=Actors.SPECIFICATION,
            action=SpecificationActions.UPDATE_LEAF,
            args={
                "specification_id": specification_id,
                "node_id": node_id,
                "value": value,
            },
        ):
            yield message


class SpecificationApproveLeafClient:
    def __init__(self, client: IPCClient) -> None:
        self._client = client

    async def execute(
        self,
        specification_id: str,
        node_id: str,
    ) -> AsyncIterator[dict]:
        async for message in self._client.execute(
            request_id=str(uuid4()),
            actor=Actors.SPECIFICATION,
            action=SpecificationActions.APPROVE_LEAF,
            args={
                "specification_id": specification_id,
                "node_id": node_id,
            },
        ):
            yield message


class SpecificationSendMessageClient:
    def __init__(self, client: IPCClient) -> None:
        self._client = client

    async def execute(
        self,
        specification_id: str,
        node_id: str,
        message: str,
    ) -> AsyncIterator[dict]:
        async for response in self._client.execute(
            request_id=str(uuid4()),
            actor=Actors.SPECIFICATION,
            action=SpecificationActions.SEND_MESSAGE,
            args={
                "specification_id": specification_id,
                "node_id": node_id,
                "message": message,
            },
        ):
            yield response


class SpecificationPreviewClient:
    def __init__(self, client: IPCClient) -> None:
        self._client = client

    async def execute(
        self,
        specification_id: str,
    ) -> AsyncIterator[dict]:
        async for message in self._client.execute(
            request_id=str(uuid4()),
            actor=Actors.SPECIFICATION,
            action=SpecificationActions.PREVIEW,
            args={"specification_id": specification_id},
        ):
            yield message


class SpecificationSaveClient:
    def __init__(self, client: IPCClient) -> None:
        self._client = client

    async def execute(
        self,
        specification_id: str,
    ) -> AsyncIterator[dict]:
        async for message in self._client.execute(
            request_id=str(uuid4()),
            actor=Actors.SPECIFICATION,
            action=SpecificationActions.SAVE,
            args={"specification_id": specification_id},
        ):
            yield message
