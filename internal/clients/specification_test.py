from __future__ import annotations

from collections.abc import AsyncIterator

import pytest

from internal.clients.specification import (
    SpecificationAddNodeClient,
    SpecificationApproveLeafClient,
    SpecificationDeleteClient,
    SpecificationDeleteNodeClient,
    SpecificationGetClient,
    SpecificationGetNodeClient,
    SpecificationGetStateClient,
    SpecificationListClient,
    SpecificationPreviewClient,
    SpecificationSaveClient,
    SpecificationSelectNodeClient,
    SpecificationSendMessageClient,
    SpecificationUpdateLeafClient,
)
from internal.models import Actors, SpecificationActions


class StubIPCClient:
    def __init__(self, messages: list[dict]) -> None:
        self.messages = messages
        self.calls: list[dict] = []

    async def execute(self, **kwargs) -> AsyncIterator[dict]:
        self.calls.append(kwargs)

        for message in self.messages:
            yield message


@pytest.fixture
def messages() -> list[dict]:
    return [
        {"type": "accepted"},
        {"type": "completed"},
    ]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("client_class", "method_args", "expected_action", "expected_args"),
    [
        (
            SpecificationListClient,
            (),
            SpecificationActions.LIST,
            {},
        ),
        (
            SpecificationGetClient,
            ("specification-1",),
            SpecificationActions.GET,
            {"specification_id": "specification-1"},
        ),
        (
            SpecificationDeleteClient,
            ("specification-1",),
            SpecificationActions.DELETE,
            {"specification_id": "specification-1"},
        ),
        (
            SpecificationGetStateClient,
            ("specification-1",),
            SpecificationActions.GET_STATE,
            {"specification_id": "specification-1"},
        ),
        (
            SpecificationSelectNodeClient,
            ("specification-1", "node-1"),
            SpecificationActions.SELECT_NODE,
            {
                "specification_id": "specification-1",
                "node_id": "node-1",
            },
        ),
        (
            SpecificationGetNodeClient,
            ("specification-1", "node-1"),
            SpecificationActions.GET_NODE,
            {
                "specification_id": "specification-1",
                "node_id": "node-1",
            },
        ),
        (
            SpecificationAddNodeClient,
            ("specification-1", "parent-1", "Goal", "goal"),
            SpecificationActions.ADD_NODE,
            {
                "specification_id": "specification-1",
                "parent_id": "parent-1",
                "component_type": "Goal",
                "name": "goal",
            },
        ),
        (
            SpecificationDeleteNodeClient,
            ("specification-1", "node-1"),
            SpecificationActions.DELETE_NODE,
            {
                "specification_id": "specification-1",
                "node_id": "node-1",
            },
        ),
        (
            SpecificationUpdateLeafClient,
            ("specification-1", "node-1", {"description": "Updated"}),
            SpecificationActions.UPDATE_LEAF,
            {
                "specification_id": "specification-1",
                "node_id": "node-1",
                "value": {"description": "Updated"},
            },
        ),
        (
            SpecificationApproveLeafClient,
            ("specification-1", "node-1"),
            SpecificationActions.APPROVE_LEAF,
            {
                "specification_id": "specification-1",
                "node_id": "node-1",
            },
        ),
        (
            SpecificationSendMessageClient,
            ("specification-1", "node-1", "Improve this component"),
            SpecificationActions.SEND_MESSAGE,
            {
                "specification_id": "specification-1",
                "node_id": "node-1",
                "message": "Improve this component",
            },
        ),
        (
            SpecificationPreviewClient,
            ("specification-1",),
            SpecificationActions.PREVIEW,
            {"specification_id": "specification-1"},
        ),
        (
            SpecificationSaveClient,
            ("specification-1",),
            SpecificationActions.SAVE,
            {"specification_id": "specification-1"},
        ),
    ],
)
async def test_specification_client_sends_request(
    client_class,
    method_args,
    expected_action,
    expected_args,
    messages,
):
    ipc_client = StubIPCClient(messages)
    client = client_class(ipc_client)

    result = [message async for message in client.execute(*method_args)]

    assert result == messages
    assert len(ipc_client.calls) == 1

    request = ipc_client.calls[0]

    assert request["actor"] == Actors.SPECIFICATION
    assert request["action"] == expected_action
    assert request["args"] == expected_args
    assert isinstance(request["request_id"], str)
    assert request["request_id"]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("client_class", "method_args"),
    [
        (SpecificationListClient, ()),
        (SpecificationGetClient, ("specification-1",)),
        (SpecificationDeleteClient, ("specification-1",)),
        (SpecificationGetStateClient, ("specification-1",)),
        (SpecificationSelectNodeClient, ("specification-1", "node-1")),
        (SpecificationGetNodeClient, ("specification-1", "node-1")),
        (
            SpecificationAddNodeClient,
            ("specification-1", "parent-1", "Goal", "goal"),
        ),
        (SpecificationDeleteNodeClient, ("specification-1", "node-1")),
        (
            SpecificationUpdateLeafClient,
            ("specification-1", "node-1", {"description": "Updated"}),
        ),
        (SpecificationApproveLeafClient, ("specification-1", "node-1")),
        (
            SpecificationSendMessageClient,
            ("specification-1", "node-1", "Improve this component"),
        ),
        (SpecificationPreviewClient, ("specification-1",)),
        (SpecificationSaveClient, ("specification-1",)),
    ],
)
async def test_specification_client_generates_unique_request_ids(
    client_class,
    method_args,
):
    ipc_client = StubIPCClient([])
    client = client_class(ipc_client)

    async for _ in client.execute(*method_args):
        pass

    async for _ in client.execute(*method_args):
        pass

    request_ids = [request["request_id"] for request in ipc_client.calls]

    assert len(request_ids) == 2
    assert len(set(request_ids)) == 2
