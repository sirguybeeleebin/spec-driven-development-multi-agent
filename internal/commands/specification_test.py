from __future__ import annotations

from copy import deepcopy
from uuid import UUID

import pytest

from internal.commands.specification import (
    SpecificationAddNodeCommand,
    SpecificationApproveLeafCommand,
    SpecificationDeleteCommand,
    SpecificationDeleteNodeCommand,
    SpecificationGetCommand,
    SpecificationGetNodeCommand,
    SpecificationGetStateCommand,
    SpecificationListCommand,
    SpecificationPreviewCommand,
    SpecificationSaveCommand,
    SpecificationSelectNodeCommand,
    SpecificationSendMessageCommand,
    SpecificationUpdateLeafCommand,
)


def create_specification() -> dict:
    return {
        "id": "specification-1",
        "type": "TaskSpecification",
        "name": "User Management",
        "children": [
            {
                "id": "goal",
                "type": "Goal",
                "name": "Goal",
                "children": [
                    {
                        "id": "goal-value",
                        "type": "GoalItem",
                        "name": "Description",
                        "value": "Manage users",
                        "approved": False,
                        "messages": [],
                    },
                ],
            },
            {
                "id": "participants",
                "type": "Participants",
                "name": "Participants",
                "children": [
                    {
                        "id": "participant-1",
                        "type": "Participant",
                        "name": "UserService",
                        "children": [
                            {
                                "id": "participant-interface",
                                "type": "Interface",
                                "name": "Interface",
                                "value": "create_user()",
                                "approved": False,
                                "messages": [],
                            },
                        ],
                    },
                ],
            },
        ],
    }


class FakeSpecificationRepository:
    def __init__(
        self,
        specifications: dict[str, dict] | None = None,
    ) -> None:
        self.specifications = specifications or {}
        self.list_calls = 0
        self.get_calls: list[str] = []
        self.save_calls: list[tuple[str, dict]] = []
        self.delete_calls: list[str] = []

    async def list(self) -> list[dict]:
        self.list_calls += 1
        return list(self.specifications.values())

    async def get(self, specification_id: str) -> dict | None:
        self.get_calls.append(specification_id)
        return self.specifications.get(specification_id)

    async def save(
        self,
        specification_id: str,
        specification: dict,
    ) -> None:
        self.save_calls.append(
            (specification_id, deepcopy(specification)),
        )
        self.specifications[specification_id] = specification

    async def delete(self, specification_id: str) -> None:
        self.delete_calls.append(specification_id)
        self.specifications.pop(specification_id, None)


class FakeComposer:
    def __init__(self) -> None:
        self.specifications: list[dict] = []

    def compose(self, specification: dict) -> str:
        self.specifications.append(deepcopy(specification))
        return "# User Management"


class FakeAgent:
    def __init__(self, result: dict | None = None) -> None:
        self.result = result
        self.contexts: list[dict] = []

    async def run(self, context: dict) -> dict | None:
        self.contexts.append(context)
        return self.result


@pytest.fixture
def specification() -> dict:
    return create_specification()


@pytest.fixture
def repository(specification: dict) -> FakeSpecificationRepository:
    return FakeSpecificationRepository(
        {"specification-1": specification},
    )


@pytest.mark.asyncio
async def test_specification_list_returns_specifications(
    repository: FakeSpecificationRepository,
) -> None:
    command = SpecificationListCommand(repository)

    result = await command.execute({})

    assert result == {
        "specifications": [
            repository.specifications["specification-1"],
        ],
    }
    assert repository.list_calls == 1


@pytest.mark.asyncio
async def test_specification_get_returns_specification(
    repository: FakeSpecificationRepository,
    specification: dict,
) -> None:
    command = SpecificationGetCommand(repository)

    result = await command.execute(
        {"specification_id": "specification-1"},
    )

    assert result == {"specification": specification}
    assert repository.get_calls == ["specification-1"]


@pytest.mark.asyncio
async def test_specification_get_returns_none_when_missing(
    repository: FakeSpecificationRepository,
) -> None:
    command = SpecificationGetCommand(repository)

    result = await command.execute(
        {"specification_id": "missing"},
    )

    assert result is None


@pytest.mark.asyncio
async def test_specification_delete_deletes_specification(
    repository: FakeSpecificationRepository,
) -> None:
    command = SpecificationDeleteCommand(repository)

    result = await command.execute(
        {"specification_id": "specification-1"},
    )

    assert result == {
        "deleted": True,
        "specification_id": "specification-1",
    }
    assert repository.delete_calls == ["specification-1"]
    assert "specification-1" not in repository.specifications


@pytest.mark.asyncio
async def test_specification_get_state_returns_specification(
    repository: FakeSpecificationRepository,
    specification: dict,
) -> None:
    command = SpecificationGetStateCommand(repository)

    result = await command.execute(
        {"specification_id": "specification-1"},
    )

    assert result == {"specification": specification}


@pytest.mark.asyncio
async def test_specification_get_state_returns_none_when_missing(
    repository: FakeSpecificationRepository,
) -> None:
    command = SpecificationGetStateCommand(repository)

    result = await command.execute(
        {"specification_id": "missing"},
    )

    assert result is None


@pytest.mark.asyncio
async def test_specification_select_node_selects_existing_node(
    repository: FakeSpecificationRepository,
) -> None:
    command = SpecificationSelectNodeCommand(repository)

    result = await command.execute(
        {
            "specification_id": "specification-1",
            "node_id": "participant-interface",
        },
    )

    assert result == {
        "selected": True,
        "node_id": "participant-interface",
    }


@pytest.mark.asyncio
async def test_specification_select_node_returns_none_for_missing_node(
    repository: FakeSpecificationRepository,
) -> None:
    command = SpecificationSelectNodeCommand(repository)

    result = await command.execute(
        {
            "specification_id": "specification-1",
            "node_id": "missing",
        },
    )

    assert result is None


@pytest.mark.asyncio
async def test_specification_select_node_returns_none_for_missing_specification(
    repository: FakeSpecificationRepository,
) -> None:
    command = SpecificationSelectNodeCommand(repository)

    result = await command.execute(
        {
            "specification_id": "missing",
            "node_id": "goal",
        },
    )

    assert result is None


@pytest.mark.asyncio
async def test_specification_get_node_returns_existing_node(
    repository: FakeSpecificationRepository,
) -> None:
    command = SpecificationGetNodeCommand(repository)

    result = await command.execute(
        {
            "specification_id": "specification-1",
            "node_id": "participant-interface",
        },
    )

    assert result == {
        "node": {
            "id": "participant-interface",
            "type": "Interface",
            "name": "Interface",
            "value": "create_user()",
            "approved": False,
            "messages": [],
        },
    }


@pytest.mark.asyncio
async def test_specification_get_node_returns_none_for_missing_node(
    repository: FakeSpecificationRepository,
) -> None:
    command = SpecificationGetNodeCommand(repository)

    result = await command.execute(
        {
            "specification_id": "specification-1",
            "node_id": "missing",
        },
    )

    assert result is None


@pytest.mark.asyncio
async def test_specification_add_node_adds_container(
    repository: FakeSpecificationRepository,
) -> None:
    command = SpecificationAddNodeCommand(repository)

    result = await command.execute(
        {
            "specification_id": "specification-1",
            "parent_id": "specification-1",
            "component_type": "Diagrams",
            "name": "Diagrams",
        },
    )

    assert result is not None

    component = result["component"]

    assert component["type"] == "Diagrams"
    assert component["name"] == "Diagrams"
    assert component["children"] == []
    UUID(component["id"])

    assert len(repository.save_calls) == 1
    assert repository.save_calls[0][0] == "specification-1"


@pytest.mark.asyncio
async def test_specification_add_node_adds_leaf(
    repository: FakeSpecificationRepository,
) -> None:
    command = SpecificationAddNodeCommand(repository)

    result = await command.execute(
        {
            "specification_id": "specification-1",
            "parent_id": "goal",
            "component_type": "Description",
            "name": "Acceptance criteria",
        },
    )

    assert result is not None

    component = result["component"]

    assert component["type"] == "Description"
    assert component["name"] == "Acceptance criteria"
    assert component["value"] == ""
    assert component["approved"] is False
    assert component["messages"] == []
    assert "children" not in component

    UUID(component["id"])

    assert len(repository.save_calls) == 1


@pytest.mark.asyncio
async def test_specification_add_node_returns_none_when_specification_missing(
    repository: FakeSpecificationRepository,
) -> None:
    command = SpecificationAddNodeCommand(repository)

    result = await command.execute(
        {
            "specification_id": "missing",
            "parent_id": "specification-1",
            "component_type": "Diagrams",
            "name": "Diagrams",
        },
    )

    assert result is None
    assert repository.save_calls == []


@pytest.mark.asyncio
async def test_specification_add_node_returns_none_when_parent_missing(
    repository: FakeSpecificationRepository,
) -> None:
    command = SpecificationAddNodeCommand(repository)

    result = await command.execute(
        {
            "specification_id": "specification-1",
            "parent_id": "missing",
            "component_type": "Diagrams",
            "name": "Diagrams",
        },
    )

    assert result is None
    assert repository.save_calls == []


@pytest.mark.asyncio
async def test_specification_add_node_returns_none_when_parent_is_leaf(
    repository: FakeSpecificationRepository,
) -> None:
    command = SpecificationAddNodeCommand(repository)

    result = await command.execute(
        {
            "specification_id": "specification-1",
            "parent_id": "goal-value",
            "component_type": "Description",
            "name": "Nested",
        },
    )

    assert result is None
    assert repository.save_calls == []


@pytest.mark.asyncio
async def test_specification_delete_node_deletes_nested_node(
    repository: FakeSpecificationRepository,
) -> None:
    command = SpecificationDeleteNodeCommand(repository)

    result = await command.execute(
        {
            "specification_id": "specification-1",
            "node_id": "participant-interface",
        },
    )

    assert result == {
        "deleted": True,
        "node_id": "participant-interface",
    }

    assert repository.specifications["specification-1"]["children"][1]["children"][0]["children"] == []

    assert len(repository.save_calls) == 1


@pytest.mark.asyncio
async def test_specification_delete_node_does_not_delete_root(
    repository: FakeSpecificationRepository,
) -> None:
    command = SpecificationDeleteNodeCommand(repository)

    result = await command.execute(
        {
            "specification_id": "specification-1",
            "node_id": "specification-1",
        },
    )

    assert result is None
    assert repository.save_calls == []


@pytest.mark.asyncio
async def test_specification_delete_node_returns_none_when_node_missing(
    repository: FakeSpecificationRepository,
) -> None:
    command = SpecificationDeleteNodeCommand(repository)

    result = await command.execute(
        {
            "specification_id": "specification-1",
            "node_id": "missing",
        },
    )

    assert result is None
    assert repository.save_calls == []


@pytest.mark.asyncio
async def test_specification_delete_node_returns_none_when_specification_missing(
    repository: FakeSpecificationRepository,
) -> None:
    command = SpecificationDeleteNodeCommand(repository)

    result = await command.execute(
        {
            "specification_id": "missing",
            "node_id": "goal",
        },
    )

    assert result is None
    assert repository.save_calls == []


@pytest.mark.asyncio
async def test_specification_update_leaf_updates_value(
    repository: FakeSpecificationRepository,
) -> None:
    command = SpecificationUpdateLeafCommand(repository)

    result = await command.execute(
        {
            "specification_id": "specification-1",
            "node_id": "goal-value",
            "value": "Manage users and permissions",
        },
    )

    assert result is not None

    component = result["component"]

    assert component["value"] == "Manage users and permissions"
    assert component["approved"] is False
    assert len(repository.save_calls) == 1


@pytest.mark.asyncio
async def test_specification_update_leaf_returns_none_for_container(
    repository: FakeSpecificationRepository,
) -> None:
    command = SpecificationUpdateLeafCommand(repository)

    result = await command.execute(
        {
            "specification_id": "specification-1",
            "node_id": "goal",
            "value": "Updated",
        },
    )

    assert result is None
    assert repository.save_calls == []


@pytest.mark.asyncio
async def test_specification_update_leaf_returns_none_for_missing_node(
    repository: FakeSpecificationRepository,
) -> None:
    command = SpecificationUpdateLeafCommand(repository)

    result = await command.execute(
        {
            "specification_id": "specification-1",
            "node_id": "missing",
            "value": "Updated",
        },
    )

    assert result is None
    assert repository.save_calls == []


@pytest.mark.asyncio
async def test_specification_update_leaf_returns_none_for_missing_specification(
    repository: FakeSpecificationRepository,
) -> None:
    command = SpecificationUpdateLeafCommand(repository)

    result = await command.execute(
        {
            "specification_id": "missing",
            "node_id": "goal-value",
            "value": "Updated",
        },
    )

    assert result is None
    assert repository.save_calls == []


@pytest.mark.asyncio
async def test_specification_approve_leaf_approves_leaf(
    repository: FakeSpecificationRepository,
) -> None:
    command = SpecificationApproveLeafCommand(repository)

    result = await command.execute(
        {
            "specification_id": "specification-1",
            "node_id": "goal-value",
        },
    )

    assert result is not None
    assert result["component"]["approved"] is True
    assert len(repository.save_calls) == 1


@pytest.mark.asyncio
async def test_specification_approve_leaf_returns_none_for_container(
    repository: FakeSpecificationRepository,
) -> None:
    command = SpecificationApproveLeafCommand(repository)

    result = await command.execute(
        {
            "specification_id": "specification-1",
            "node_id": "goal",
        },
    )

    assert result is None
    assert repository.save_calls == []


@pytest.mark.asyncio
async def test_specification_approve_leaf_returns_none_for_missing_node(
    repository: FakeSpecificationRepository,
) -> None:
    command = SpecificationApproveLeafCommand(repository)

    result = await command.execute(
        {
            "specification_id": "specification-1",
            "node_id": "missing",
        },
    )

    assert result is None
    assert repository.save_calls == []


@pytest.mark.asyncio
async def test_specification_send_message_updates_leaf(
    repository: FakeSpecificationRepository,
) -> None:
    agent = FakeAgent(
        {
            "value": "Updated goal",
            "message": "Goal updated",
        },
    )
    command = SpecificationSendMessageCommand(repository, agent)

    result = await command.execute(
        {
            "specification_id": "specification-1",
            "node_id": "goal-value",
            "message": "Add permissions management",
        },
    )

    assert result is not None

    component = result["component"]

    assert component["value"] == "Updated goal"
    assert component["approved"] is False
    assert component["messages"] == [
        {
            "role": "user",
            "content": "Add permissions management",
        },
        {
            "role": "assistant",
            "content": "Goal updated",
        },
    ]

    assert len(agent.contexts) == 1
    assert agent.contexts[0]["message"] == "Add permissions management"
    assert agent.contexts[0]["component"] is component

    assert len(repository.save_calls) == 2


@pytest.mark.asyncio
async def test_specification_send_message_passes_approved_components(
    repository: FakeSpecificationRepository,
) -> None:
    specification = repository.specifications["specification-1"]
    specification["children"][0]["children"][0]["approved"] = True
    specification["children"][1]["children"][0]["children"][0]["approved"] = True

    agent = FakeAgent(
        {
            "value": "Updated",
            "message": "Updated",
        },
    )
    command = SpecificationSendMessageCommand(repository, agent)

    await command.execute(
        {
            "specification_id": "specification-1",
            "node_id": "goal-value",
            "message": "Update goal",
        },
    )

    approved_components = agent.contexts[0]["approved_components"]

    assert {component["id"] for component in approved_components} == {
        "goal-value",
        "participant-interface",
    }

    assert all(component is not specification["children"][0]["children"][0] for component in approved_components)


@pytest.mark.asyncio
async def test_specification_send_message_returns_none_when_agent_returns_none(
    repository: FakeSpecificationRepository,
) -> None:
    agent = FakeAgent(result=None)
    command = SpecificationSendMessageCommand(repository, agent)

    result = await command.execute(
        {
            "specification_id": "specification-1",
            "node_id": "goal-value",
            "message": "Update goal",
        },
    )

    assert result is None

    component = repository.specifications["specification-1"]["children"][0]["children"][0]

    assert component["messages"] == [
        {
            "role": "user",
            "content": "Update goal",
        },
    ]

    assert len(repository.save_calls) == 1


@pytest.mark.asyncio
async def test_specification_send_message_returns_none_for_container(
    repository: FakeSpecificationRepository,
) -> None:
    agent = FakeAgent(
        {
            "value": "Updated",
            "message": "Updated",
        },
    )
    command = SpecificationSendMessageCommand(repository, agent)

    result = await command.execute(
        {
            "specification_id": "specification-1",
            "node_id": "goal",
            "message": "Update goal",
        },
    )

    assert result is None
    assert agent.contexts == []
    assert repository.save_calls == []


@pytest.mark.asyncio
async def test_specification_send_message_returns_none_for_missing_node(
    repository: FakeSpecificationRepository,
) -> None:
    agent = FakeAgent()
    command = SpecificationSendMessageCommand(repository, agent)

    result = await command.execute(
        {
            "specification_id": "specification-1",
            "node_id": "missing",
            "message": "Update goal",
        },
    )

    assert result is None
    assert agent.contexts == []
    assert repository.save_calls == []


@pytest.mark.asyncio
async def test_specification_send_message_returns_none_for_missing_specification(
    repository: FakeSpecificationRepository,
) -> None:
    agent = FakeAgent()
    command = SpecificationSendMessageCommand(repository, agent)

    result = await command.execute(
        {
            "specification_id": "missing",
            "node_id": "goal-value",
            "message": "Update goal",
        },
    )

    assert result is None
    assert agent.contexts == []
    assert repository.save_calls == []


@pytest.mark.asyncio
async def test_specification_preview_composes_markdown(
    repository: FakeSpecificationRepository,
    specification: dict,
) -> None:
    composer = FakeComposer()
    command = SpecificationPreviewCommand(repository, composer)

    result = await command.execute(
        {"specification_id": "specification-1"},
    )

    assert result == {"markdown": "# User Management"}
    assert composer.specifications == [specification]


@pytest.mark.asyncio
async def test_specification_preview_returns_none_when_missing(
    repository: FakeSpecificationRepository,
) -> None:
    composer = FakeComposer()
    command = SpecificationPreviewCommand(repository, composer)

    result = await command.execute(
        {"specification_id": "missing"},
    )

    assert result is None
    assert composer.specifications == []


@pytest.mark.asyncio
async def test_specification_save_saves_specification(
    repository: FakeSpecificationRepository,
) -> None:
    command = SpecificationSaveCommand(repository)

    result = await command.execute(
        {"specification_id": "specification-1"},
    )

    assert result == {
        "saved": True,
        "specification_id": "specification-1",
    }

    assert len(repository.save_calls) == 1
    assert repository.save_calls[0][0] == "specification-1"


@pytest.mark.asyncio
async def test_specification_save_returns_none_when_missing(
    repository: FakeSpecificationRepository,
) -> None:
    command = SpecificationSaveCommand(repository)

    result = await command.execute(
        {"specification_id": "missing"},
    )

    assert result is None
    assert repository.save_calls == []
