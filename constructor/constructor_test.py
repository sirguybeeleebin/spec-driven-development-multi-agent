from collections.abc import AsyncIterator

import pytest

from constructor.constructor import Constructor
from models import (
    ChatComponentUpdated,
    ChatContentReceived,
    ChatMessage,
    ChatMessageFailed,
    ChatMessageReceived,
    Component,
    ComponentAdded,
    ComponentAdding,
    ComponentAdditionFailed,
    ComponentApprovalFailed,
    ComponentApproved,
    ComponentApproving,
    ComponentDeleted,
    ComponentDeleting,
    ComponentDeletionFailed,
    ComponentSelected,
    ComponentSelecting,
    ComponentSelectionFailed,
    ComponentTypes,
    ComponentUpdated,
    ComponentUpdateFailed,
    ComponentUpdating,
    Loaded,
    LoadFailed,
    Loading,
    Preview,
    PreviewGenerated,
    PreviewGenerating,
    PreviewGenerationFailed,
    Saved,
    SaveFailed,
    Saving,
    Specification,
)

SPECIFICATION_ID = "auth-service"
COMPONENT_ID = "authentication"
PARENT_COMPONENT_ID = "participants"


@pytest.fixture
def component_data() -> dict:
    return {
        "id": COMPONENT_ID,
        "type": "component",
        "name": "Authentication",
        "definition_path": "participants.authentication",
        "value": {},
        "children": [
            {
                "id": "login",
                "type": "field",
                "name": "Login",
                "definition_path": "participants.authentication.login",
                "value": {"description": "User login"},
                "children": [],
                "messages": [
                    {
                        "role": "user",
                        "content": "Describe login",
                    },
                    {
                        "role": "assistant",
                        "content": "Login description",
                    },
                ],
                "approved": True,
            },
        ],
        "messages": [
            {
                "role": "user",
                "content": "Describe authentication",
            },
            {
                "role": "assistant",
                "content": "Authentication description",
            },
        ],
        "approved": True,
    }


@pytest.fixture
def specification_data(component_data: dict) -> dict:
    return {
        "id": SPECIFICATION_ID,
        "name": "Auth Service",
        "children": [component_data],
    }


@pytest.fixture
def component() -> Component:
    return Component(
        id=COMPONENT_ID,
        type=ComponentTypes.COMPONENT,
        name="Authentication",
        definition_path="participants.authentication",
        value={},
        children=[
            Component(
                id="login",
                type=ComponentTypes.FIELD,
                name="Login",
                definition_path="participants.authentication.login",
                value={"description": "User login"},
                children=[],
                messages=[
                    ChatMessage(
                        role="user",
                        content="Describe login",
                    ),
                    ChatMessage(
                        role="assistant",
                        content="Login description",
                    ),
                ],
                approved=True,
            ),
        ],
        messages=[
            ChatMessage(
                role="user",
                content="Describe authentication",
            ),
            ChatMessage(
                role="assistant",
                content="Authentication description",
            ),
        ],
        approved=True,
    )


@pytest.fixture
def specification(component: Component) -> Specification:
    return Specification(
        id=SPECIFICATION_ID,
        name="Auth Service",
        children=[component],
    )


class StubClient:
    def __init__(
        self,
        messages: list[dict] | None = None,
        error: Exception | None = None,
    ) -> None:
        self.messages = messages or []
        self.error = error
        self.args: tuple | None = None

    async def execute(self, *args) -> AsyncIterator[dict]:
        self.args = args

        if self.error is not None:
            raise self.error

        for message in self.messages:
            yield message


@pytest.fixture
def clients() -> dict[str, StubClient]:
    return {
        "get_state": StubClient(),
        "get_component": StubClient(),
        "get_parent_component": StubClient(),
        "add_component": StubClient(),
        "delete_component": StubClient(),
        "update_component": StubClient(),
        "approve_component": StubClient(),
        "send_message": StubClient(),
        "preview": StubClient(),
        "save": StubClient(),
    }


@pytest.fixture
def constructor(clients: dict[str, StubClient]) -> Constructor:
    return Constructor(
        specification_id=SPECIFICATION_ID,
        get_state_client=clients["get_state"],
        get_component_client=clients["get_component"],
        get_parent_component_client=clients["get_parent_component"],
        add_component_client=clients["add_component"],
        delete_component_client=clients["delete_component"],
        update_component_client=clients["update_component"],
        approve_component_client=clients["approve_component"],
        send_message_client=clients["send_message"],
        preview_client=clients["preview"],
        save_client=clients["save"],
    )


async def collect(iterator) -> list:
    return [event async for event in iterator]


def event(content: str) -> dict:
    return {
        "type": "event",
        "content": content,
    }


def response(**data) -> dict:
    return {
        "type": "response",
        **data,
    }


def error(message: str) -> dict:
    return {
        "type": "error",
        "error": message,
    }


# ---------------------------------------------------------------------------
# Load
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_load_returns_loaded_specification(
    constructor: Constructor,
    clients: dict[str, StubClient],
    specification_data: dict,
    specification: Specification,
) -> None:
    clients["get_state"].messages = [
        response(specification=specification_data),
    ]

    result = await collect(constructor.load())

    assert result == [Loaded(specification)]
    assert clients["get_state"].args == (SPECIFICATION_ID,)


@pytest.mark.asyncio
async def test_load_returns_loading_events(
    constructor: Constructor,
    clients: dict[str, StubClient],
    specification_data: dict,
    specification: Specification,
) -> None:
    clients["get_state"].messages = [
        event("Loading specification"),
        response(specification=specification_data),
    ]

    result = await collect(constructor.load())

    assert result == [
        Loading("Loading specification"),
        Loaded(specification),
    ]


@pytest.mark.asyncio
async def test_load_returns_failure_on_error(
    constructor: Constructor,
    clients: dict[str, StubClient],
) -> None:
    clients["get_state"].messages = [
        error("Repository error"),
    ]

    result = await collect(constructor.load())

    assert result == [LoadFailed("Repository error")]


@pytest.mark.asyncio
async def test_load_returns_failure_without_response(
    constructor: Constructor,
    clients: dict[str, StubClient],
) -> None:
    clients["get_state"].messages = [
        event("Loading specification"),
    ]

    result = await collect(constructor.load())

    assert result == [
        Loading("Loading specification"),
        LoadFailed("Get state completed without a response."),
    ]


@pytest.mark.asyncio
async def test_load_returns_failure_on_client_exception(
    constructor: Constructor,
    clients: dict[str, StubClient],
) -> None:
    clients["get_state"].error = RuntimeError("Connection failed")

    result = await collect(constructor.load())

    assert result == [LoadFailed("Connection failed")]


# ---------------------------------------------------------------------------
# Get component
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_get_component_returns_selected_component(
    constructor: Constructor,
    clients: dict[str, StubClient],
    component_data: dict,
    component: Component,
) -> None:
    clients["get_component"].messages = [
        response(component=component_data),
    ]

    result = await collect(constructor.get_component(COMPONENT_ID))

    assert result == [ComponentSelected(component)]
    assert clients["get_component"].args == (
        SPECIFICATION_ID,
        COMPONENT_ID,
    )


@pytest.mark.asyncio
async def test_get_component_returns_selecting_events(
    constructor: Constructor,
    clients: dict[str, StubClient],
    component_data: dict,
    component: Component,
) -> None:
    clients["get_component"].messages = [
        event("Selecting component"),
        response(component=component_data),
    ]

    result = await collect(constructor.get_component(COMPONENT_ID))

    assert result == [
        ComponentSelecting("Selecting component"),
        ComponentSelected(component),
    ]


@pytest.mark.asyncio
async def test_get_component_returns_failure_on_error(
    constructor: Constructor,
    clients: dict[str, StubClient],
) -> None:
    clients["get_component"].messages = [
        error("Component not found"),
    ]

    result = await collect(constructor.get_component(COMPONENT_ID))

    assert result == [
        ComponentSelectionFailed("Component not found"),
    ]


@pytest.mark.asyncio
async def test_get_component_returns_failure_for_unexpected_component(
    constructor: Constructor,
    clients: dict[str, StubClient],
    component_data: dict,
) -> None:
    component_data["id"] = "unexpected"
    clients["get_component"].messages = [
        response(component=component_data),
    ]

    result = await collect(constructor.get_component(COMPONENT_ID))

    assert result == [
        ComponentSelectionFailed("Unexpected component: unexpected"),
    ]


@pytest.mark.asyncio
async def test_get_component_returns_failure_without_response(
    constructor: Constructor,
    clients: dict[str, StubClient],
) -> None:
    clients["get_component"].messages = [
        event("Selecting component"),
    ]

    result = await collect(constructor.get_component(COMPONENT_ID))

    assert result == [
        ComponentSelecting("Selecting component"),
        ComponentSelectionFailed(
            "Get component completed without a response.",
        ),
    ]


@pytest.mark.asyncio
async def test_get_component_returns_failure_on_client_exception(
    constructor: Constructor,
    clients: dict[str, StubClient],
) -> None:
    clients["get_component"].error = RuntimeError("Connection failed")

    result = await collect(constructor.get_component(COMPONENT_ID))

    assert result == [
        ComponentSelectionFailed("Connection failed"),
    ]


# ---------------------------------------------------------------------------
# Get parent component
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_get_parent_component_id_returns_parent_id(
    constructor: Constructor,
    clients: dict[str, StubClient],
) -> None:
    clients["get_parent_component"].messages = [
        response(parent_component_id=PARENT_COMPONENT_ID),
    ]

    result = await constructor.get_parent_component_id(COMPONENT_ID)

    assert result == PARENT_COMPONENT_ID
    assert clients["get_parent_component"].args == (
        SPECIFICATION_ID,
        COMPONENT_ID,
    )


@pytest.mark.asyncio
async def test_get_parent_component_id_returns_none_for_root_component(
    constructor: Constructor,
    clients: dict[str, StubClient],
) -> None:
    clients["get_parent_component"].messages = [
        response(parent_component_id=None),
    ]

    result = await constructor.get_parent_component_id(COMPONENT_ID)

    assert result is None


@pytest.mark.asyncio
async def test_get_parent_component_id_raises_on_error(
    constructor: Constructor,
    clients: dict[str, StubClient],
) -> None:
    clients["get_parent_component"].messages = [
        error("Component not found"),
    ]

    with pytest.raises(RuntimeError, match="Component not found"):
        await constructor.get_parent_component_id(COMPONENT_ID)


@pytest.mark.asyncio
async def test_get_parent_component_id_raises_without_response(
    constructor: Constructor,
    clients: dict[str, StubClient],
) -> None:
    clients["get_parent_component"].messages = [
        event("Getting parent component"),
    ]

    with pytest.raises(
        RuntimeError,
        match="Get parent component completed without a response",
    ):
        await constructor.get_parent_component_id(COMPONENT_ID)


@pytest.mark.asyncio
async def test_get_parent_component_id_propagates_client_exception(
    constructor: Constructor,
    clients: dict[str, StubClient],
) -> None:
    clients["get_parent_component"].error = RuntimeError("Connection failed")

    with pytest.raises(RuntimeError, match="Connection failed"):
        await constructor.get_parent_component_id(COMPONENT_ID)


# ---------------------------------------------------------------------------
# Add component
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_add_component_returns_added_component(
    constructor: Constructor,
    clients: dict[str, StubClient],
    component_data: dict,
    specification_data: dict,
    component: Component,
    specification: Specification,
) -> None:
    clients["add_component"].messages = [
        response(
            component=component_data,
            specification=specification_data,
        ),
    ]

    result = await collect(
        constructor.add_component(
            PARENT_COMPONENT_ID,
            COMPONENT_ID,
            ComponentTypes.COMPONENT,
            "Authentication",
        ),
    )

    assert result == [
        ComponentAdded(component, specification),
    ]
    assert clients["add_component"].args == (
        SPECIFICATION_ID,
        PARENT_COMPONENT_ID,
        COMPONENT_ID,
        ComponentTypes.COMPONENT,
        "Authentication",
    )


@pytest.mark.asyncio
async def test_add_component_returns_adding_events(
    constructor: Constructor,
    clients: dict[str, StubClient],
    component_data: dict,
    specification_data: dict,
    component: Component,
    specification: Specification,
) -> None:
    clients["add_component"].messages = [
        event("Adding component"),
        response(
            component=component_data,
            specification=specification_data,
        ),
    ]

    result = await collect(
        constructor.add_component(
            PARENT_COMPONENT_ID,
            COMPONENT_ID,
            ComponentTypes.COMPONENT,
            "Authentication",
        ),
    )

    assert result == [
        ComponentAdding("Adding component"),
        ComponentAdded(component, specification),
    ]


@pytest.mark.asyncio
async def test_add_component_returns_failure_on_error(
    constructor: Constructor,
    clients: dict[str, StubClient],
) -> None:
    clients["add_component"].messages = [
        error("Cannot add component"),
    ]

    result = await collect(
        constructor.add_component(
            PARENT_COMPONENT_ID,
            COMPONENT_ID,
            ComponentTypes.COMPONENT,
            "Authentication",
        ),
    )

    assert result == [
        ComponentAdditionFailed("Cannot add component"),
    ]


@pytest.mark.asyncio
async def test_add_component_returns_failure_for_unexpected_component(
    constructor: Constructor,
    clients: dict[str, StubClient],
    component_data: dict,
) -> None:
    component_data["id"] = "unexpected"
    clients["add_component"].messages = [
        response(
            component=component_data,
            specification={
                "id": SPECIFICATION_ID,
                "name": "Auth Service",
                "children": [],
            },
        ),
    ]

    result = await collect(
        constructor.add_component(
            PARENT_COMPONENT_ID,
            COMPONENT_ID,
            ComponentTypes.COMPONENT,
            "Authentication",
        ),
    )

    assert result == [
        ComponentAdditionFailed("Unexpected component: unexpected"),
    ]


@pytest.mark.asyncio
async def test_add_component_returns_failure_without_response(
    constructor: Constructor,
    clients: dict[str, StubClient],
) -> None:
    clients["add_component"].messages = [
        event("Adding component"),
    ]

    result = await collect(
        constructor.add_component(
            PARENT_COMPONENT_ID,
            COMPONENT_ID,
            ComponentTypes.COMPONENT,
            "Authentication",
        ),
    )

    assert result == [
        ComponentAdding("Adding component"),
        ComponentAdditionFailed(
            "Add component completed without a response.",
        ),
    ]


@pytest.mark.asyncio
async def test_add_component_returns_failure_on_client_exception(
    constructor: Constructor,
    clients: dict[str, StubClient],
) -> None:
    clients["add_component"].error = RuntimeError("Connection failed")

    result = await collect(
        constructor.add_component(
            PARENT_COMPONENT_ID,
            COMPONENT_ID,
            ComponentTypes.COMPONENT,
            "Authentication",
        ),
    )

    assert result == [
        ComponentAdditionFailed("Connection failed"),
    ]


# ---------------------------------------------------------------------------
# Delete component
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_delete_component_returns_deleted_component(
    constructor: Constructor,
    clients: dict[str, StubClient],
    specification_data: dict,
    specification: Specification,
) -> None:
    clients["delete_component"].messages = [
        response(specification=specification_data),
    ]

    result = await collect(constructor.delete_component(COMPONENT_ID))

    assert result == [
        ComponentDeleted(COMPONENT_ID, specification),
    ]
    assert clients["delete_component"].args == (
        SPECIFICATION_ID,
        COMPONENT_ID,
    )


@pytest.mark.asyncio
async def test_delete_component_returns_deleting_events(
    constructor: Constructor,
    clients: dict[str, StubClient],
    specification_data: dict,
    specification: Specification,
) -> None:
    clients["delete_component"].messages = [
        event("Deleting component"),
        response(specification=specification_data),
    ]

    result = await collect(constructor.delete_component(COMPONENT_ID))

    assert result == [
        ComponentDeleting("Deleting component"),
        ComponentDeleted(COMPONENT_ID, specification),
    ]


@pytest.mark.asyncio
async def test_delete_component_returns_failure_on_error(
    constructor: Constructor,
    clients: dict[str, StubClient],
) -> None:
    clients["delete_component"].messages = [
        error("Cannot delete component"),
    ]

    result = await collect(constructor.delete_component(COMPONENT_ID))

    assert result == [
        ComponentDeletionFailed("Cannot delete component"),
    ]


@pytest.mark.asyncio
async def test_delete_component_returns_failure_without_response(
    constructor: Constructor,
    clients: dict[str, StubClient],
) -> None:
    clients["delete_component"].messages = [
        event("Deleting component"),
    ]

    result = await collect(constructor.delete_component(COMPONENT_ID))

    assert result == [
        ComponentDeleting("Deleting component"),
        ComponentDeletionFailed(
            "Delete component completed without a response.",
        ),
    ]


@pytest.mark.asyncio
async def test_delete_component_returns_failure_on_client_exception(
    constructor: Constructor,
    clients: dict[str, StubClient],
) -> None:
    clients["delete_component"].error = RuntimeError("Connection failed")

    result = await collect(constructor.delete_component(COMPONENT_ID))

    assert result == [
        ComponentDeletionFailed("Connection failed"),
    ]


# ---------------------------------------------------------------------------
# Update component
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_update_component_returns_updated_component(
    constructor: Constructor,
    clients: dict[str, StubClient],
    component_data: dict,
    specification_data: dict,
    component: Component,
    specification: Specification,
) -> None:
    value = {"description": "Updated authentication"}

    clients["update_component"].messages = [
        response(
            component=component_data,
            specification=specification_data,
        ),
    ]

    result = await collect(
        constructor.update_component(COMPONENT_ID, value),
    )

    assert result == [
        ComponentUpdated(component, specification),
    ]
    assert clients["update_component"].args == (
        SPECIFICATION_ID,
        COMPONENT_ID,
        value,
    )


@pytest.mark.asyncio
async def test_update_component_returns_updating_events(
    constructor: Constructor,
    clients: dict[str, StubClient],
    component_data: dict,
    specification_data: dict,
    component: Component,
    specification: Specification,
) -> None:
    clients["update_component"].messages = [
        event("Updating component"),
        response(
            component=component_data,
            specification=specification_data,
        ),
    ]

    result = await collect(
        constructor.update_component(COMPONENT_ID, {"name": "Updated"}),
    )

    assert result == [
        ComponentUpdating("Updating component"),
        ComponentUpdated(component, specification),
    ]


@pytest.mark.asyncio
async def test_update_component_returns_failure_on_error(
    constructor: Constructor,
    clients: dict[str, StubClient],
) -> None:
    clients["update_component"].messages = [
        error("Cannot update component"),
    ]

    result = await collect(
        constructor.update_component(COMPONENT_ID, {}),
    )

    assert result == [
        ComponentUpdateFailed("Cannot update component"),
    ]


@pytest.mark.asyncio
async def test_update_component_returns_failure_for_unexpected_component(
    constructor: Constructor,
    clients: dict[str, StubClient],
    component_data: dict,
    specification_data: dict,
) -> None:
    component_data["id"] = "unexpected"
    clients["update_component"].messages = [
        response(
            component=component_data,
            specification=specification_data,
        ),
    ]

    result = await collect(
        constructor.update_component(COMPONENT_ID, {}),
    )

    assert result == [
        ComponentUpdateFailed("Unexpected component: unexpected"),
    ]


@pytest.mark.asyncio
async def test_update_component_returns_failure_without_response(
    constructor: Constructor,
    clients: dict[str, StubClient],
) -> None:
    clients["update_component"].messages = [
        event("Updating component"),
    ]

    result = await collect(
        constructor.update_component(COMPONENT_ID, {}),
    )

    assert result == [
        ComponentUpdating("Updating component"),
        ComponentUpdateFailed(
            "Update component completed without a response.",
        ),
    ]


@pytest.mark.asyncio
async def test_update_component_returns_failure_on_client_exception(
    constructor: Constructor,
    clients: dict[str, StubClient],
) -> None:
    clients["update_component"].error = RuntimeError("Connection failed")

    result = await collect(
        constructor.update_component(COMPONENT_ID, {}),
    )

    assert result == [
        ComponentUpdateFailed("Connection failed"),
    ]


# ---------------------------------------------------------------------------
# Approve component
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_approve_component_returns_approved_component(
    constructor: Constructor,
    clients: dict[str, StubClient],
    component_data: dict,
    specification_data: dict,
    component: Component,
    specification: Specification,
) -> None:
    clients["approve_component"].messages = [
        response(
            component=component_data,
            specification=specification_data,
        ),
    ]

    result = await collect(constructor.approve_component(COMPONENT_ID))

    assert result == [
        ComponentApproved(component, specification),
    ]
    assert clients["approve_component"].args == (
        SPECIFICATION_ID,
        COMPONENT_ID,
    )


@pytest.mark.asyncio
async def test_approve_component_returns_approving_events(
    constructor: Constructor,
    clients: dict[str, StubClient],
    component_data: dict,
    specification_data: dict,
    component: Component,
    specification: Specification,
) -> None:
    clients["approve_component"].messages = [
        event("Approving component"),
        response(
            component=component_data,
            specification=specification_data,
        ),
    ]

    result = await collect(constructor.approve_component(COMPONENT_ID))

    assert result == [
        ComponentApproving("Approving component"),
        ComponentApproved(component, specification),
    ]


@pytest.mark.asyncio
async def test_approve_component_returns_failure_on_error(
    constructor: Constructor,
    clients: dict[str, StubClient],
) -> None:
    clients["approve_component"].messages = [
        error("Cannot approve component"),
    ]

    result = await collect(constructor.approve_component(COMPONENT_ID))

    assert result == [
        ComponentApprovalFailed("Cannot approve component"),
    ]


@pytest.mark.asyncio
async def test_approve_component_returns_failure_for_unexpected_component(
    constructor: Constructor,
    clients: dict[str, StubClient],
    component_data: dict,
    specification_data: dict,
) -> None:
    component_data["id"] = "unexpected"
    clients["approve_component"].messages = [
        response(
            component=component_data,
            specification=specification_data,
        ),
    ]

    result = await collect(constructor.approve_component(COMPONENT_ID))

    assert result == [
        ComponentApprovalFailed("Unexpected component: unexpected"),
    ]


@pytest.mark.asyncio
async def test_approve_component_returns_failure_without_response(
    constructor: Constructor,
    clients: dict[str, StubClient],
) -> None:
    clients["approve_component"].messages = [
        event("Approving component"),
    ]

    result = await collect(constructor.approve_component(COMPONENT_ID))

    assert result == [
        ComponentApproving("Approving component"),
        ComponentApprovalFailed(
            "Approve component completed without a response.",
        ),
    ]


@pytest.mark.asyncio
async def test_approve_component_returns_failure_on_client_exception(
    constructor: Constructor,
    clients: dict[str, StubClient],
) -> None:
    clients["approve_component"].error = RuntimeError("Connection failed")

    result = await collect(constructor.approve_component(COMPONENT_ID))

    assert result == [
        ComponentApprovalFailed("Connection failed"),
    ]


# ---------------------------------------------------------------------------
# Send message
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_send_message_returns_assistant_message_and_updated_component(
    constructor: Constructor,
    clients: dict[str, StubClient],
    component_data: dict,
    specification_data: dict,
    component: Component,
    specification: Specification,
) -> None:
    clients["send_message"].messages = [
        response(
            component=component_data,
            specification=specification_data,
        ),
    ]

    result = await collect(
        constructor.send_message(COMPONENT_ID, "Improve authentication"),
    )

    assert result == [
        ChatMessageReceived(
            ChatMessage(
                role="assistant",
                content="Authentication description",
            ),
        ),
        ChatComponentUpdated(component, specification),
    ]
    assert clients["send_message"].args == (
        SPECIFICATION_ID,
        COMPONENT_ID,
        "Improve authentication",
    )


@pytest.mark.asyncio
async def test_send_message_returns_content_events(
    constructor: Constructor,
    clients: dict[str, StubClient],
    component_data: dict,
    specification_data: dict,
    component: Component,
    specification: Specification,
) -> None:
    clients["send_message"].messages = [
        event("Generating response"),
        response(
            component=component_data,
            specification=specification_data,
        ),
    ]

    result = await collect(
        constructor.send_message(COMPONENT_ID, "Improve authentication"),
    )

    assert result == [
        ChatContentReceived("Generating response"),
        ChatMessageReceived(
            ChatMessage(
                role="assistant",
                content="Authentication description",
            ),
        ),
        ChatComponentUpdated(component, specification),
    ]


@pytest.mark.asyncio
async def test_send_message_does_not_emit_user_messages(
    constructor: Constructor,
    clients: dict[str, StubClient],
    component_data: dict,
    specification_data: dict,
) -> None:
    user_message = ChatMessage(
        role="user",
        content="User message",
    )
    component_data["messages"] = [
        {
            "role": user_message.role,
            "content": user_message.content,
        },
    ]

    clients["send_message"].messages = [
        response(
            component=component_data,
            specification=specification_data,
        ),
    ]

    result = await collect(
        constructor.send_message(COMPONENT_ID, "Question"),
    )

    assert len(result) == 1
    assert isinstance(result[0], ChatComponentUpdated)
    assert result[0].component.messages == [user_message]


@pytest.mark.asyncio
async def test_send_message_returns_failure_on_error(
    constructor: Constructor,
    clients: dict[str, StubClient],
) -> None:
    clients["send_message"].messages = [
        error("Agent failed"),
    ]

    result = await collect(
        constructor.send_message(COMPONENT_ID, "Question"),
    )

    assert result == [
        ChatMessageFailed("Agent failed"),
    ]


@pytest.mark.asyncio
async def test_send_message_returns_failure_for_unexpected_component(
    constructor: Constructor,
    clients: dict[str, StubClient],
    component_data: dict,
    specification_data: dict,
) -> None:
    component_data["id"] = "unexpected"
    clients["send_message"].messages = [
        response(
            component=component_data,
            specification=specification_data,
        ),
    ]

    result = await collect(
        constructor.send_message(COMPONENT_ID, "Question"),
    )

    assert result == [
        ChatMessageFailed("Unexpected component: unexpected"),
    ]


@pytest.mark.asyncio
async def test_send_message_returns_failure_without_response(
    constructor: Constructor,
    clients: dict[str, StubClient],
) -> None:
    clients["send_message"].messages = [
        event("Generating response"),
    ]

    result = await collect(
        constructor.send_message(COMPONENT_ID, "Question"),
    )

    assert result == [
        ChatContentReceived("Generating response"),
        ChatMessageFailed(
            "Send message completed without a response.",
        ),
    ]


@pytest.mark.asyncio
async def test_send_message_returns_failure_on_client_exception(
    constructor: Constructor,
    clients: dict[str, StubClient],
) -> None:
    clients["send_message"].error = RuntimeError("Connection failed")

    result = await collect(
        constructor.send_message(COMPONENT_ID, "Question"),
    )

    assert result == [
        ChatMessageFailed("Connection failed"),
    ]


# ---------------------------------------------------------------------------
# Preview
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_preview_returns_generated_preview(
    constructor: Constructor,
    clients: dict[str, StubClient],
) -> None:
    clients["preview"].messages = [
        response(markdown="# Auth Service"),
    ]

    result = await collect(constructor.preview())

    assert result == [
        PreviewGenerated(Preview(markdown="# Auth Service")),
    ]
    assert clients["preview"].args == (SPECIFICATION_ID,)


@pytest.mark.asyncio
async def test_preview_returns_generating_events(
    constructor: Constructor,
    clients: dict[str, StubClient],
) -> None:
    clients["preview"].messages = [
        event("Generating preview"),
        response(markdown="# Auth Service"),
    ]

    result = await collect(constructor.preview())

    assert result == [
        PreviewGenerating("Generating preview"),
        PreviewGenerated(Preview(markdown="# Auth Service")),
    ]


@pytest.mark.asyncio
async def test_preview_returns_failure_on_error(
    constructor: Constructor,
    clients: dict[str, StubClient],
) -> None:
    clients["preview"].messages = [
        error("Composer failed"),
    ]

    result = await collect(constructor.preview())

    assert result == [
        PreviewGenerationFailed("Composer failed"),
    ]


@pytest.mark.parametrize(
    "markdown",
    [
        "",
        " ",
        "\n\t",
        None,
        123,
        {},
    ],
)
@pytest.mark.asyncio
async def test_preview_returns_failure_for_invalid_markdown(
    constructor: Constructor,
    clients: dict[str, StubClient],
    markdown,
) -> None:
    clients["preview"].messages = [
        response(markdown=markdown),
    ]

    result = await collect(constructor.preview())

    assert result == [
        PreviewGenerationFailed("Invalid markdown in response."),
    ]


@pytest.mark.asyncio
async def test_preview_returns_failure_without_response(
    constructor: Constructor,
    clients: dict[str, StubClient],
) -> None:
    clients["preview"].messages = [
        event("Generating preview"),
    ]

    result = await collect(constructor.preview())

    assert result == [
        PreviewGenerating("Generating preview"),
        PreviewGenerationFailed(
            "Preview completed without a response.",
        ),
    ]


@pytest.mark.asyncio
async def test_preview_returns_failure_on_client_exception(
    constructor: Constructor,
    clients: dict[str, StubClient],
) -> None:
    clients["preview"].error = RuntimeError("Connection failed")

    result = await collect(constructor.preview())

    assert result == [
        PreviewGenerationFailed("Connection failed"),
    ]


# ---------------------------------------------------------------------------
# Save
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_save_returns_saved(
    constructor: Constructor,
    clients: dict[str, StubClient],
) -> None:
    clients["save"].messages = [
        response(saved=True),
    ]

    result = await collect(constructor.save())

    assert result == [Saved(SPECIFICATION_ID)]
    assert clients["save"].args == (SPECIFICATION_ID,)


@pytest.mark.asyncio
async def test_save_returns_saving_events(
    constructor: Constructor,
    clients: dict[str, StubClient],
) -> None:
    clients["save"].messages = [
        event("Saving specification"),
        response(saved=True),
    ]

    result = await collect(constructor.save())

    assert result == [
        Saving("Saving specification"),
        Saved(SPECIFICATION_ID),
    ]


@pytest.mark.asyncio
async def test_save_returns_failure_on_error(
    constructor: Constructor,
    clients: dict[str, StubClient],
) -> None:
    clients["save"].messages = [
        error("Repository error"),
    ]

    result = await collect(constructor.save())

    assert result == [
        SaveFailed("Repository error"),
    ]


@pytest.mark.asyncio
async def test_save_returns_failure_without_response(
    constructor: Constructor,
    clients: dict[str, StubClient],
) -> None:
    clients["save"].messages = [
        event("Saving specification"),
    ]

    result = await collect(constructor.save())

    assert result == [
        Saving("Saving specification"),
        SaveFailed("Save completed without a response."),
    ]


@pytest.mark.asyncio
async def test_save_returns_failure_on_client_exception(
    constructor: Constructor,
    clients: dict[str, StubClient],
) -> None:
    clients["save"].error = RuntimeError("Connection failed")

    result = await collect(constructor.save())

    assert result == [
        SaveFailed("Connection failed"),
    ]
