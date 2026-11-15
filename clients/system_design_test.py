from __future__ import annotations

from collections.abc import AsyncIterator

import pytest

from clients.system_design import (
    SystemDesignAddComponentClient,
    SystemDesignApproveComponentClient,
    SystemDesignDeleteComponentClient,
    SystemDesignGetComponentClient,
    SystemDesignGetParentComponentClient,
    SystemDesignGetStateClient,
    SystemDesignPreviewClient,
    SystemDesignSaveClient,
    SystemDesignSendMessageClient,
    SystemDesignUpdateComponentClient,
)
from models import Actors, ComponentTypes, SystemDesignActions


class StubIPCClient:
    def __init__(self, messages: list[dict]) -> None:
        self.messages = messages
        self.request_id: str | None = None
        self.actor: Actors | None = None
        self.action: SystemDesignActions | None = None
        self.args: dict | None = None

    async def execute(
        self,
        request_id: str,
        actor: Actors,
        action: SystemDesignActions,
        args: dict,
    ) -> AsyncIterator[dict]:
        self.request_id = request_id
        self.actor = actor
        self.action = action
        self.args = args

        for message in self.messages:
            yield message


@pytest.mark.asyncio
async def test_get_state_client_forwards_messages() -> None:
    expected = [
        {"type": "event", "content": "Loading specification"},
        {
            "type": "response",
            "specification": {
                "id": "specification-1",
                "name": "Specification",
                "children": [],
            },
        },
    ]
    ipc = StubIPCClient(expected)

    client = SystemDesignGetStateClient(ipc)

    messages = [message async for message in client.execute("specification-1")]

    assert messages == expected
    assert messages[0] is expected[0]
    assert messages[1] is expected[1]

    assert ipc.actor is Actors.SYSTEM_DESIGNER
    assert ipc.action is SystemDesignActions.GET_STATE
    assert ipc.args == {"specification_id": "specification-1"}
    assert ipc.request_id


@pytest.mark.asyncio
async def test_get_component_client_forwards_messages() -> None:
    expected = [
        {"type": "event", "content": "Loading component"},
        {
            "type": "response",
            "component": {
                "id": "component-1",
                "type": "component",
                "name": "Component",
                "children": [],
            },
        },
    ]
    ipc = StubIPCClient(expected)

    client = SystemDesignGetComponentClient(ipc)

    messages = [
        message
        async for message in client.execute(
            "specification-1",
            "component-1",
        )
    ]

    assert messages == expected
    assert messages[0] is expected[0]
    assert messages[1] is expected[1]

    assert ipc.actor is Actors.SYSTEM_DESIGNER
    assert ipc.action is SystemDesignActions.GET_COMPONENT
    assert ipc.args == {
        "specification_id": "specification-1",
        "component_id": "component-1",
    }
    assert ipc.request_id


@pytest.mark.asyncio
async def test_get_parent_component_client_forwards_messages() -> None:
    expected = [
        {"type": "event", "content": "Loading parent component"},
        {
            "type": "response",
            "parent_component_id": "parent-1",
        },
    ]
    ipc = StubIPCClient(expected)

    client = SystemDesignGetParentComponentClient(ipc)

    messages = [
        message
        async for message in client.execute(
            "specification-1",
            "component-1",
        )
    ]

    assert messages == expected
    assert messages[0] is expected[0]
    assert messages[1] is expected[1]

    assert ipc.actor is Actors.SYSTEM_DESIGNER
    assert ipc.action is SystemDesignActions.GET_PARENT_COMPONENT
    assert ipc.args == {
        "specification_id": "specification-1",
        "component_id": "component-1",
    }
    assert ipc.request_id


@pytest.mark.asyncio
async def test_add_component_client_forwards_messages() -> None:
    expected = [
        {"type": "event", "content": "Adding component"},
        {
            "type": "response",
            "component": {
                "id": "component-1",
                "type": "component",
                "name": "Component",
                "children": [],
            },
        },
    ]
    ipc = StubIPCClient(expected)

    client = SystemDesignAddComponentClient(ipc)

    messages = [
        message
        async for message in client.execute(
            specification_id="specification-1",
            parent_component_id="parent-1",
            component_id="component-1",
            component_type=ComponentTypes.COMPONENT,
            name="Component",
        )
    ]

    assert messages == expected
    assert messages[0] is expected[0]
    assert messages[1] is expected[1]

    assert ipc.actor is Actors.SYSTEM_DESIGNER
    assert ipc.action is SystemDesignActions.ADD_COMPONENT
    assert ipc.args == {
        "specification_id": "specification-1",
        "parent_component_id": "parent-1",
        "component_id": "component-1",
        "component_type": ComponentTypes.COMPONENT,
        "name": "Component",
    }
    assert ipc.request_id


@pytest.mark.asyncio
async def test_delete_component_client_forwards_messages() -> None:
    expected = [
        {"type": "event", "content": "Deleting component"},
        {"type": "response"},
    ]
    ipc = StubIPCClient(expected)

    client = SystemDesignDeleteComponentClient(ipc)

    messages = [
        message
        async for message in client.execute(
            "specification-1",
            "component-1",
        )
    ]

    assert messages == expected
    assert messages[0] is expected[0]
    assert messages[1] is expected[1]

    assert ipc.actor is Actors.SYSTEM_DESIGNER
    assert ipc.action is SystemDesignActions.DELETE_COMPONENT
    assert ipc.args == {
        "specification_id": "specification-1",
        "component_id": "component-1",
    }
    assert ipc.request_id


@pytest.mark.asyncio
async def test_update_component_client_forwards_messages() -> None:
    value = {"name": "Updated"}
    expected = [
        {"type": "event", "content": "Updating component"},
        {
            "type": "response",
            "component": {
                "id": "component-1",
                "type": "component",
                "name": "Updated",
                "value": value,
            },
        },
    ]
    ipc = StubIPCClient(expected)

    client = SystemDesignUpdateComponentClient(ipc)

    messages = [
        message
        async for message in client.execute(
            specification_id="specification-1",
            component_id="component-1",
            value=value,
        )
    ]

    assert messages == expected
    assert messages[0] is expected[0]
    assert messages[1] is expected[1]

    assert ipc.actor is Actors.SYSTEM_DESIGNER
    assert ipc.action is SystemDesignActions.UPDATE_COMPONENT
    assert ipc.args == {
        "specification_id": "specification-1",
        "component_id": "component-1",
        "value": value,
    }
    assert ipc.request_id


@pytest.mark.asyncio
async def test_approve_component_client_forwards_messages() -> None:
    expected = [
        {"type": "event", "content": "Approving component"},
        {
            "type": "response",
            "component": {
                "id": "component-1",
                "type": "component",
                "name": "Component",
                "approved": True,
            },
        },
    ]
    ipc = StubIPCClient(expected)

    client = SystemDesignApproveComponentClient(ipc)

    messages = [
        message
        async for message in client.execute(
            "specification-1",
            "component-1",
        )
    ]

    assert messages == expected
    assert messages[0] is expected[0]
    assert messages[1] is expected[1]

    assert ipc.actor is Actors.SYSTEM_DESIGNER
    assert ipc.action is SystemDesignActions.APPROVE_COMPONENT
    assert ipc.args == {
        "specification_id": "specification-1",
        "component_id": "component-1",
    }
    assert ipc.request_id


@pytest.mark.asyncio
async def test_send_message_client_forwards_messages() -> None:
    expected = [
        {"type": "event", "content": "Sending message"},
        {
            "type": "response",
            "component": {
                "id": "component-1",
                "type": "component",
                "name": "Component",
                "messages": [
                    {
                        "role": "user",
                        "content": "Update component",
                    },
                ],
            },
        },
    ]
    ipc = StubIPCClient(expected)

    client = SystemDesignSendMessageClient(ipc)

    messages = [
        message
        async for message in client.execute(
            specification_id="specification-1",
            component_id="component-1",
            message="Update component",
        )
    ]

    assert messages == expected
    assert messages[0] is expected[0]
    assert messages[1] is expected[1]

    assert ipc.actor is Actors.SYSTEM_DESIGNER
    assert ipc.action is SystemDesignActions.SEND_MESSAGE
    assert ipc.args == {
        "specification_id": "specification-1",
        "component_id": "component-1",
        "message": "Update component",
    }
    assert ipc.request_id


@pytest.mark.asyncio
async def test_preview_client_forwards_messages() -> None:
    expected = [
        {"type": "event", "content": "Generating preview"},
        {
            "type": "response",
            "markdown": "# Specification",
        },
    ]
    ipc = StubIPCClient(expected)

    client = SystemDesignPreviewClient(ipc)

    messages = [message async for message in client.execute("specification-1")]

    assert messages == expected
    assert messages[0] is expected[0]
    assert messages[1] is expected[1]

    assert ipc.actor is Actors.SYSTEM_DESIGNER
    assert ipc.action is SystemDesignActions.PREVIEW
    assert ipc.args == {"specification_id": "specification-1"}
    assert ipc.request_id


@pytest.mark.asyncio
async def test_save_client_forwards_messages() -> None:
    expected = [
        {"type": "event", "content": "Saving specification"},
        {"type": "response"},
    ]
    ipc = StubIPCClient(expected)

    client = SystemDesignSaveClient(ipc)

    messages = [message async for message in client.execute("specification-1")]

    assert messages == expected
    assert messages[0] is expected[0]
    assert messages[1] is expected[1]

    assert ipc.actor is Actors.SYSTEM_DESIGNER
    assert ipc.action is SystemDesignActions.SAVE
    assert ipc.args == {"specification_id": "specification-1"}
    assert ipc.request_id


@pytest.mark.asyncio
async def test_component_clients_preserve_event_and_error_order() -> None:
    expected = [
        {"type": "event", "content": "Processing component"},
        {"type": "error", "error": "Component operation failed"},
    ]
    ipc = StubIPCClient(expected)

    clients = [
        SystemDesignGetComponentClient(ipc),
        SystemDesignDeleteComponentClient(ipc),
        SystemDesignApproveComponentClient(ipc),
    ]

    for client in clients:
        messages = [
            message
            async for message in client.execute(
                "specification-1",
                "component-1",
            )
        ]

        assert messages == expected


@pytest.mark.asyncio
async def test_all_clients_generate_request_id() -> None:
    clients = [
        (
            SystemDesignGetStateClient,
            ("specification-1",),
        ),
        (
            SystemDesignGetComponentClient,
            ("specification-1", "component-1"),
        ),
        (
            SystemDesignGetParentComponentClient,
            ("specification-1", "component-1"),
        ),
        (
            SystemDesignAddComponentClient,
            (
                "specification-1",
                "parent-1",
                "component-1",
                ComponentTypes.COMPONENT,
                "Component",
            ),
        ),
        (
            SystemDesignDeleteComponentClient,
            ("specification-1", "component-1"),
        ),
        (
            SystemDesignUpdateComponentClient,
            ("specification-1", "component-1", {}),
        ),
        (
            SystemDesignApproveComponentClient,
            ("specification-1", "component-1"),
        ),
        (
            SystemDesignSendMessageClient,
            ("specification-1", "component-1", "Message"),
        ),
        (
            SystemDesignPreviewClient,
            ("specification-1",),
        ),
        (
            SystemDesignSaveClient,
            ("specification-1",),
        ),
    ]

    for client_type, args in clients:
        ipc = StubIPCClient([])
        client = client_type(ipc)

        async for _ in client.execute(*args):
            pass

        assert ipc.request_id is not None
        assert len(ipc.request_id) == 36
