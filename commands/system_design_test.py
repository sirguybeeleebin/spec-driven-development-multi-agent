from __future__ import annotations

from copy import deepcopy

import pytest

from commands.system_design import (
    SystemDesignAddComponentCommand,
    SystemDesignApproveComponentCommand,
    SystemDesignDeleteComponentCommand,
    SystemDesignGetComponentCommand,
    SystemDesignGetParentComponentCommand,
    SystemDesignGetStateCommand,
    SystemDesignPreviewCommand,
    SystemDesignSaveCommand,
    SystemDesignSendMessageCommand,
    SystemDesignUpdateComponentCommand,
)
from models import ComponentTypes


class SpecificationRepositoryStub:
    def __init__(self, specification: dict) -> None:
        self.specification = specification
        self.saved: list[tuple[str, dict]] = []

    async def get(self, specification_id: str) -> dict | None:
        if specification_id != self.specification["id"]:
            return None

        return self.specification

    async def save(
        self,
        specification_id: str,
        specification: dict,
    ) -> None:
        self.saved.append((specification_id, deepcopy(specification)))


class ComposerStub:
    def __init__(self, markdown: str = "# Auth Service") -> None:
        self.markdown = markdown
        self.received: dict | None = None

    def compose(self, specification: dict) -> str:
        self.received = specification
        return self.markdown


class AgentStub:
    def __init__(self, result: dict | None = None) -> None:
        self.result = (
            deepcopy(result)
            if result is not None
            else {
                "final": {
                    "value": {"content": "Updated interface"},
                    "message": "Updated AuthService interface",
                },
                "messages": [],
                "metrics": [],
            }
        )
        self.received: dict | None = None

    async def run(self, context: dict) -> dict:
        self.received = context
        return deepcopy(self.result)


@pytest.fixture
def auth_service() -> dict:
    return {
        "id": "auth_service",
        "type": ComponentTypes.COMPONENT,
        "name": "Participant",
        "definition_path": ["participants", "participant"],
        "approved": True,
        "children": [
            {
                "id": "auth_service_fqn",
                "type": ComponentTypes.FIELD,
                "name": "FQN",
                "definition_path": [
                    "participants",
                    "participant",
                    "fqn",
                ],
                "value": {"content": "services.auth.AuthService"},
                "approved": True,
                "children": [],
                "messages": [],
            },
            {
                "id": "auth_service_role",
                "type": ComponentTypes.FIELD,
                "name": "Role",
                "definition_path": [
                    "participants",
                    "participant",
                    "role",
                ],
                "value": {"content": "target"},
                "approved": True,
                "children": [],
                "messages": [],
            },
            {
                "id": "auth_service_interface",
                "type": ComponentTypes.FIELD,
                "name": "Interface",
                "definition_path": [
                    "participants",
                    "participant",
                    "interface",
                ],
                "value": {"content": "class AuthService: ..."},
                "approved": True,
                "children": [],
                "messages": [],
            },
        ],
    }


@pytest.fixture
def user_repository() -> dict:
    return {
        "id": "user_repository",
        "type": ComponentTypes.COMPONENT,
        "name": "Participant",
        "definition_path": ["participants", "participant"],
        "approved": True,
        "children": [
            {
                "id": "user_repository_fqn",
                "type": ComponentTypes.FIELD,
                "name": "FQN",
                "definition_path": [
                    "participants",
                    "participant",
                    "fqn",
                ],
                "value": {"content": "services.auth.UserRepository"},
                "approved": True,
                "children": [],
                "messages": [],
            },
            {
                "id": "user_repository_role",
                "type": ComponentTypes.FIELD,
                "name": "Role",
                "definition_path": [
                    "participants",
                    "participant",
                    "role",
                ],
                "value": {"content": "related"},
                "approved": True,
                "children": [],
                "messages": [],
            },
        ],
    }


@pytest.fixture
def authentication_error() -> dict:
    return {
        "id": "authentication_error",
        "type": ComponentTypes.COMPONENT,
        "name": "Participant",
        "definition_path": ["participants", "participant"],
        "approved": True,
        "children": [
            {
                "id": "authentication_error_fqn",
                "type": ComponentTypes.FIELD,
                "name": "FQN",
                "definition_path": [
                    "participants",
                    "participant",
                    "fqn",
                ],
                "value": {
                    "content": "services.auth.AuthenticationError",
                },
                "approved": True,
                "children": [],
                "messages": [],
            },
            {
                "id": "authentication_error_definition",
                "type": ComponentTypes.FIELD,
                "name": "Definition",
                "definition_path": [
                    "participants",
                    "participant",
                    "definition",
                ],
                "value": {
                    "content": "class AuthenticationError(Exception): ...",
                },
                "approved": True,
                "children": [],
                "messages": [],
            },
        ],
    }


@pytest.fixture
def user_model() -> dict:
    return {
        "id": "user_model",
        "type": ComponentTypes.COMPONENT,
        "name": "Participant",
        "definition_path": ["participants", "participant"],
        "approved": True,
        "children": [
            {
                "id": "user_model_fqn",
                "type": ComponentTypes.FIELD,
                "name": "FQN",
                "definition_path": [
                    "participants",
                    "participant",
                    "fqn",
                ],
                "value": {"content": "models.user.User"},
                "approved": True,
                "children": [],
                "messages": [],
            },
            {
                "id": "user_model_role",
                "type": ComponentTypes.FIELD,
                "name": "Role",
                "definition_path": [
                    "participants",
                    "participant",
                    "role",
                ],
                "value": {"content": "related"},
                "approved": True,
                "children": [],
                "messages": [],
            },
            {
                "id": "user_model_definition",
                "type": ComponentTypes.FIELD,
                "name": "Definition",
                "definition_path": [
                    "participants",
                    "participant",
                    "definition",
                ],
                "value": {
                    "content": "@dataclass(frozen=True, slots=True)",
                },
                "approved": True,
                "children": [],
                "messages": [],
            },
        ],
    }


@pytest.fixture
def participants(
    auth_service: dict,
    user_repository: dict,
    authentication_error: dict,
    user_model: dict,
) -> dict:
    return {
        "id": "participants",
        "type": ComponentTypes.COMPONENT,
        "name": "Participants",
        "definition_path": ["participants"],
        "approved": True,
        "children": [
            auth_service,
            user_repository,
            authentication_error,
            user_model,
        ],
    }


@pytest.fixture
def diagrams() -> dict:
    return {
        "id": "diagrams",
        "type": ComponentTypes.COMPONENT,
        "name": "Diagrams",
        "definition_path": ["diagrams"],
        "approved": True,
        "children": [
            {
                "id": "sequence_diagram",
                "type": ComponentTypes.FIELD,
                "name": "Sequence Diagram",
                "definition_path": ["diagrams", "sequence"],
                "value": {
                    "content": (
                        "sequenceDiagram\n"
                        "Client->>AuthService: authenticate(email, password)\n"
                        "AuthService->>UserRepository: get_by_email(email)"
                    ),
                },
                "approved": True,
                "children": [],
                "messages": [],
            },
            {
                "id": "activity_diagram",
                "type": ComponentTypes.FIELD,
                "name": "Activity Diagram",
                "definition_path": ["diagrams", "activity"],
                "value": {
                    "content": ("flowchart TD\nA[Receive credentials] --> B[Find user]"),
                },
                "approved": True,
                "children": [],
                "messages": [],
            },
        ],
    }


@pytest.fixture
def gherkins() -> dict:
    return {
        "id": "gherkin",
        "type": ComponentTypes.COMPONENT,
        "name": "Gherkins",
        "definition_path": ["gherkin"],
        "approved": True,
        "children": [
            {
                "id": "successful_authentication",
                "type": ComponentTypes.COMPONENT,
                "name": "Scenario",
                "definition_path": ["gherkin", "scenario"],
                "approved": True,
                "children": [
                    {
                        "id": "successful_authentication_name",
                        "type": ComponentTypes.FIELD,
                        "name": "Scenario",
                        "definition_path": [
                            "gherkin",
                            "scenario",
                            "name",
                        ],
                        "value": {
                            "content": "Successful authentication",
                        },
                        "approved": True,
                        "children": [],
                        "messages": [],
                    },
                    {
                        "id": "successful_authentication_given",
                        "type": ComponentTypes.FIELD,
                        "name": "Given",
                        "definition_path": [
                            "gherkin",
                            "scenario",
                            "given",
                        ],
                        "value": {
                            "content": ('a user with email "alice@example.com" exists'),
                        },
                        "approved": True,
                        "children": [],
                        "messages": [],
                    },
                ],
            },
            {
                "id": "incorrect_password",
                "type": ComponentTypes.COMPONENT,
                "name": "Scenario",
                "definition_path": ["gherkin", "scenario"],
                "approved": True,
                "children": [
                    {
                        "id": "incorrect_password_name",
                        "type": ComponentTypes.FIELD,
                        "name": "Scenario",
                        "definition_path": [
                            "gherkin",
                            "scenario",
                            "name",
                        ],
                        "value": {
                            "content": "Authentication with an incorrect password",
                        },
                        "approved": True,
                        "children": [],
                        "messages": [],
                    },
                ],
            },
        ],
    }


@pytest.fixture
def specification(
    participants: dict,
    diagrams: dict,
    gherkins: dict,
) -> dict:
    return {
        "id": "auth-service",
        "name": "Auth Service",
        "children": [
            {
                "id": "goal",
                "type": ComponentTypes.FIELD,
                "name": "Goal",
                "definition_path": ["goal"],
                "value": {
                    "content": "Implement user authentication functionality.",
                },
                "approved": True,
                "children": [],
                "messages": [],
            },
            participants,
            diagrams,
            gherkins,
        ],
    }


@pytest.fixture
def repository(
    specification: dict,
) -> SpecificationRepositoryStub:
    return SpecificationRepositoryStub(specification)


@pytest.mark.asyncio
async def test_get_state_returns_specification(
    repository: SpecificationRepositoryStub,
    specification: dict,
) -> None:
    command = SystemDesignGetStateCommand(repository)

    result = await command.execute(
        {
            "specification_id": "auth-service",
        }
    )

    assert result == {"specification": specification}


@pytest.mark.asyncio
async def test_get_state_returns_empty_dict_for_unknown_specification(
    repository: SpecificationRepositoryStub,
) -> None:
    command = SystemDesignGetStateCommand(repository)

    assert await command.execute({"specification_id": "unknown"}) == {}


@pytest.mark.asyncio
async def test_get_component_returns_nested_component(
    repository: SpecificationRepositoryStub,
    auth_service: dict,
) -> None:
    command = SystemDesignGetComponentCommand(repository)

    result = await command.execute(
        {
            "specification_id": "auth-service",
            "component_id": "auth_service",
        }
    )

    assert result == {"component": auth_service}


@pytest.mark.asyncio
async def test_get_component_returns_nested_field(
    repository: SpecificationRepositoryStub,
    auth_service: dict,
) -> None:
    command = SystemDesignGetComponentCommand(repository)

    result = await command.execute(
        {
            "specification_id": "auth-service",
            "component_id": "auth_service_interface",
        }
    )

    assert result == {"component": auth_service["children"][2]}


@pytest.mark.asyncio
async def test_get_component_returns_deeply_nested_field(
    repository: SpecificationRepositoryStub,
    gherkins: dict,
) -> None:
    command = SystemDesignGetComponentCommand(repository)

    result = await command.execute(
        {
            "specification_id": "auth-service",
            "component_id": "successful_authentication_given",
        }
    )

    assert result == {
        "component": gherkins["children"][0]["children"][1],
    }


@pytest.mark.asyncio
async def test_get_component_returns_empty_dict_for_unknown_component(
    repository: SpecificationRepositoryStub,
) -> None:
    command = SystemDesignGetComponentCommand(repository)

    assert (
        await command.execute(
            {
                "specification_id": "auth-service",
                "component_id": "unknown",
            }
        )
        == {}
    )


@pytest.mark.asyncio
async def test_get_component_returns_empty_dict_for_unknown_specification(
    repository: SpecificationRepositoryStub,
) -> None:
    command = SystemDesignGetComponentCommand(repository)

    assert (
        await command.execute(
            {
                "specification_id": "unknown",
                "component_id": "auth_service",
            }
        )
        == {}
    )


@pytest.mark.asyncio
async def test_get_parent_component_returns_specification_for_root_component(
    repository: SpecificationRepositoryStub,
) -> None:
    command = SystemDesignGetParentComponentCommand(repository)

    result = await command.execute(
        {
            "specification_id": "auth-service",
            "component_id": "goal",
        }
    )

    assert result == {
        "parent_component_id": "auth-service",
    }


@pytest.mark.asyncio
async def test_get_parent_component_returns_nested_parent(
    repository: SpecificationRepositoryStub,
) -> None:
    command = SystemDesignGetParentComponentCommand(repository)

    result = await command.execute(
        {
            "specification_id": "auth-service",
            "component_id": "auth_service_interface",
        }
    )

    assert result == {
        "parent_component_id": "auth_service",
    }


@pytest.mark.asyncio
async def test_get_parent_component_returns_deeply_nested_parent(
    repository: SpecificationRepositoryStub,
) -> None:
    command = SystemDesignGetParentComponentCommand(repository)

    result = await command.execute(
        {
            "specification_id": "auth-service",
            "component_id": "successful_authentication_given",
        }
    )

    assert result == {
        "parent_component_id": "successful_authentication",
    }


@pytest.mark.asyncio
async def test_get_parent_component_returns_empty_dict_for_unknown_component(
    repository: SpecificationRepositoryStub,
) -> None:
    command = SystemDesignGetParentComponentCommand(repository)

    result = await command.execute(
        {
            "specification_id": "auth-service",
            "component_id": "unknown",
        }
    )

    assert result == {}


@pytest.mark.asyncio
async def test_get_parent_component_returns_empty_dict_for_unknown_specification(
    repository: SpecificationRepositoryStub,
) -> None:
    command = SystemDesignGetParentComponentCommand(repository)

    result = await command.execute(
        {
            "specification_id": "unknown",
            "component_id": "auth_service",
        }
    )

    assert result == {}


@pytest.mark.asyncio
async def test_add_component_to_specification(
    repository: SpecificationRepositoryStub,
) -> None:
    command = SystemDesignAddComponentCommand(repository)

    result = await command.execute(
        {
            "specification_id": "auth-service",
            "parent_component_id": "auth-service",
            "component_id": "audit",
            "component_type": ComponentTypes.COMPONENT,
            "name": "Audit",
            "definition": {
                "type": ComponentTypes.COMPONENT,
            },
        }
    )

    assert result == {
        "component": {
            "id": "audit",
            "type": ComponentTypes.COMPONENT,
            "name": "Audit",
            "definition_path": ["audit"],
            "approved": False,
            "children": [],
        },
    }
    assert repository.specification["children"][-1] == result["component"]
    assert len(repository.saved) == 1


@pytest.mark.asyncio
async def test_add_field_to_specification(
    repository: SpecificationRepositoryStub,
) -> None:
    default = {"content": "Service description"}
    command = SystemDesignAddComponentCommand(repository)

    result = await command.execute(
        {
            "specification_id": "auth-service",
            "parent_component_id": "auth-service",
            "component_id": "description",
            "component_type": ComponentTypes.FIELD,
            "name": "Description",
            "definition": {
                "type": ComponentTypes.FIELD,
                "default": default,
            },
        }
    )

    assert result == {
        "component": {
            "id": "description",
            "type": ComponentTypes.FIELD,
            "name": "Description",
            "definition_path": ["description"],
            "approved": False,
            "children": [],
            "value": default,
            "messages": [],
        },
    }
    assert len(repository.saved) == 1


@pytest.mark.asyncio
async def test_add_component_to_nested_parent(
    repository: SpecificationRepositoryStub,
    participants: dict,
) -> None:
    command = SystemDesignAddComponentCommand(repository)

    result = await command.execute(
        {
            "specification_id": "auth-service",
            "parent_component_id": "participants",
            "component_id": "participant",
            "component_type": ComponentTypes.COMPONENT,
            "name": "New Participant",
            "definition": {
                "type": ComponentTypes.COMPONENT,
                "parent_children": ["participant"],
            },
        }
    )

    assert result == {
        "component": {
            "id": "participant",
            "type": ComponentTypes.COMPONENT,
            "name": "New Participant",
            "definition_path": ["participants", "participant"],
            "approved": False,
            "children": [],
        },
    }
    assert participants["children"][-1] == result["component"]
    assert len(repository.saved) == 1


@pytest.mark.asyncio
async def test_add_component_rejects_mismatched_type(
    repository: SpecificationRepositoryStub,
) -> None:
    command = SystemDesignAddComponentCommand(repository)

    result = await command.execute(
        {
            "specification_id": "auth-service",
            "parent_component_id": "auth-service",
            "component_id": "new_field",
            "component_type": ComponentTypes.COMPONENT,
            "name": "New Field",
            "definition": {
                "type": ComponentTypes.FIELD,
                "default": {"content": ""},
            },
        }
    )

    assert result == {}
    assert repository.saved == []


@pytest.mark.asyncio
async def test_add_component_rejects_unknown_parent(
    repository: SpecificationRepositoryStub,
) -> None:
    command = SystemDesignAddComponentCommand(repository)

    result = await command.execute(
        {
            "specification_id": "auth-service",
            "parent_component_id": "unknown",
            "component_id": "new_field",
            "component_type": ComponentTypes.FIELD,
            "name": "New Field",
            "definition": {
                "type": ComponentTypes.FIELD,
                "default": {"content": ""},
            },
        }
    )

    assert result == {}
    assert repository.saved == []


@pytest.mark.asyncio
async def test_add_component_rejects_field_as_parent(
    repository: SpecificationRepositoryStub,
) -> None:
    command = SystemDesignAddComponentCommand(repository)

    result = await command.execute(
        {
            "specification_id": "auth-service",
            "parent_component_id": "goal",
            "component_id": "new_field",
            "component_type": ComponentTypes.FIELD,
            "name": "New Field",
            "definition": {
                "type": ComponentTypes.FIELD,
                "default": {"content": ""},
            },
        }
    )

    assert result == {}
    assert repository.saved == []


@pytest.mark.asyncio
async def test_add_component_rejects_child_not_allowed_by_definition(
    repository: SpecificationRepositoryStub,
) -> None:
    command = SystemDesignAddComponentCommand(repository)

    result = await command.execute(
        {
            "specification_id": "auth-service",
            "parent_component_id": "participants",
            "component_id": "participant",
            "component_type": ComponentTypes.COMPONENT,
            "name": "Participant",
            "definition": {
                "type": ComponentTypes.COMPONENT,
                "parent_children": [],
            },
        }
    )

    assert result == {}
    assert repository.saved == []


@pytest.mark.asyncio
async def test_add_field_copies_default_value(
    repository: SpecificationRepositoryStub,
) -> None:
    default = {"content": "Repository interface"}
    command = SystemDesignAddComponentCommand(repository)

    result = await command.execute(
        {
            "specification_id": "auth-service",
            "parent_component_id": "auth-service",
            "component_id": "new_field",
            "component_type": ComponentTypes.FIELD,
            "name": "Interface",
            "definition": {
                "type": ComponentTypes.FIELD,
                "default": default,
            },
        }
    )

    assert result != {}

    result["component"]["value"]["content"] = "Changed"

    assert default == {"content": "Repository interface"}


@pytest.mark.asyncio
async def test_add_component_returns_empty_dict_for_unknown_specification(
    repository: SpecificationRepositoryStub,
) -> None:
    command = SystemDesignAddComponentCommand(repository)

    result = await command.execute(
        {
            "specification_id": "unknown",
            "parent_component_id": "unknown",
            "component_id": "audit",
            "component_type": ComponentTypes.COMPONENT,
            "name": "Audit",
            "definition": {
                "type": ComponentTypes.COMPONENT,
            },
        }
    )

    assert result == {}
    assert repository.saved == []


@pytest.mark.asyncio
async def test_delete_nested_field(
    repository: SpecificationRepositoryStub,
    auth_service: dict,
) -> None:
    command = SystemDesignDeleteComponentCommand(repository)

    result = await command.execute(
        {
            "specification_id": "auth-service",
            "component_id": "auth_service_interface",
        }
    )

    assert result == {
        "deleted": True,
        "component_id": "auth_service_interface",
    }
    assert [child["id"] for child in auth_service["children"]] == [
        "auth_service_fqn",
        "auth_service_role",
    ]
    assert len(repository.saved) == 1


@pytest.mark.asyncio
async def test_delete_nested_component(
    repository: SpecificationRepositoryStub,
    participants: dict,
) -> None:
    command = SystemDesignDeleteComponentCommand(repository)

    result = await command.execute(
        {
            "specification_id": "auth-service",
            "component_id": "auth_service",
        }
    )

    assert result == {
        "deleted": True,
        "component_id": "auth_service",
    }
    assert [child["id"] for child in participants["children"]] == [
        "user_repository",
        "authentication_error",
        "user_model",
    ]
    assert len(repository.saved) == 1


@pytest.mark.asyncio
async def test_delete_component_returns_empty_dict_for_unknown_component(
    repository: SpecificationRepositoryStub,
) -> None:
    command = SystemDesignDeleteComponentCommand(repository)

    result = await command.execute(
        {
            "specification_id": "auth-service",
            "component_id": "unknown",
        }
    )

    assert result == {}
    assert repository.saved == []


@pytest.mark.asyncio
async def test_delete_component_returns_empty_dict_for_unknown_specification(
    repository: SpecificationRepositoryStub,
) -> None:
    command = SystemDesignDeleteComponentCommand(repository)

    result = await command.execute(
        {
            "specification_id": "unknown",
            "component_id": "auth_service",
        }
    )

    assert result == {}
    assert repository.saved == []


@pytest.mark.asyncio
async def test_update_field_value(
    repository: SpecificationRepositoryStub,
    auth_service: dict,
) -> None:
    command = SystemDesignUpdateComponentCommand(repository)
    value = {"content": "class AuthService: authenticate(...) ..."}

    result = await command.execute(
        {
            "specification_id": "auth-service",
            "component_id": "auth_service_interface",
            "value": value,
        }
    )

    interface = auth_service["children"][2]

    assert result == {"component": interface}
    assert interface["value"] == value
    assert interface["approved"] is False
    assert len(repository.saved) == 1


@pytest.mark.asyncio
async def test_update_component_copies_value(
    repository: SpecificationRepositoryStub,
    auth_service: dict,
) -> None:
    command = SystemDesignUpdateComponentCommand(repository)
    value = {"content": "Updated interface"}

    await command.execute(
        {
            "specification_id": "auth-service",
            "component_id": "auth_service_interface",
            "value": value,
        }
    )

    value["content"] = "Changed afterwards"

    assert auth_service["children"][2]["value"] == {
        "content": "Updated interface",
    }


@pytest.mark.asyncio
async def test_update_component_rejects_component(
    repository: SpecificationRepositoryStub,
) -> None:
    command = SystemDesignUpdateComponentCommand(repository)

    result = await command.execute(
        {
            "specification_id": "auth-service",
            "component_id": "auth_service",
            "value": {"content": "Invalid"},
        }
    )

    assert result == {}
    assert repository.saved == []


@pytest.mark.asyncio
async def test_update_component_rejects_unknown_component(
    repository: SpecificationRepositoryStub,
) -> None:
    command = SystemDesignUpdateComponentCommand(repository)

    result = await command.execute(
        {
            "specification_id": "auth-service",
            "component_id": "unknown",
            "value": {"content": "Invalid"},
        }
    )

    assert result == {}
    assert repository.saved == []


@pytest.mark.asyncio
async def test_update_component_returns_empty_dict_for_unknown_specification(
    repository: SpecificationRepositoryStub,
) -> None:
    command = SystemDesignUpdateComponentCommand(repository)

    result = await command.execute(
        {
            "specification_id": "unknown",
            "component_id": "auth_service_interface",
            "value": {"content": "Invalid"},
        }
    )

    assert result == {}
    assert repository.saved == []


@pytest.mark.asyncio
async def test_approve_component(
    repository: SpecificationRepositoryStub,
    auth_service: dict,
) -> None:
    auth_service["children"][2]["approved"] = False
    command = SystemDesignApproveComponentCommand(repository)

    result = await command.execute(
        {
            "specification_id": "auth-service",
            "component_id": "auth_service_interface",
        }
    )

    assert result == {"component": auth_service["children"][2]}
    assert auth_service["children"][2]["approved"] is True
    assert len(repository.saved) == 1


@pytest.mark.asyncio
async def test_approve_component_returns_empty_dict_for_unknown_component(
    repository: SpecificationRepositoryStub,
) -> None:
    command = SystemDesignApproveComponentCommand(repository)

    result = await command.execute(
        {
            "specification_id": "auth-service",
            "component_id": "unknown",
        }
    )

    assert result == {}
    assert repository.saved == []


@pytest.mark.asyncio
async def test_approve_component_returns_empty_dict_for_unknown_specification(
    repository: SpecificationRepositoryStub,
) -> None:
    command = SystemDesignApproveComponentCommand(repository)

    result = await command.execute(
        {
            "specification_id": "unknown",
            "component_id": "auth_service",
        }
    )

    assert result == {}
    assert repository.saved == []


@pytest.mark.asyncio
async def test_send_message_updates_field(
    repository: SpecificationRepositoryStub,
    auth_service: dict,
) -> None:
    agent = AgentStub()
    command = SystemDesignSendMessageCommand(repository, agent)

    result = await command.execute(
        {
            "specification_id": "auth-service",
            "component_id": "auth_service_interface",
            "message": "Improve the authenticate method documentation.",
        }
    )

    interface = auth_service["children"][2]

    assert result == {"component": interface}
    assert interface["value"] == {"content": "Updated interface"}
    assert interface["approved"] is False
    assert interface["messages"] == [
        {
            "role": "user",
            "content": "Improve the authenticate method documentation.",
        },
        {
            "role": "assistant",
            "content": "Updated AuthService interface",
        },
    ]

    assert agent.received is not None
    assert agent.received["component_id"] == "auth_service_interface"
    assert agent.received["message"] == ("Improve the authenticate method documentation.")

    agent_specification = agent.received["specification"]

    assert agent_specification["id"] == "auth-service"

    agent_participants = agent_specification["children"][1]
    agent_auth_service = agent_participants["children"][0]
    agent_interface = agent_auth_service["children"][2]

    assert agent_interface["id"] == "auth_service_interface"
    assert agent_interface["messages"] == []

    saved_interface = repository.saved[-1][1]["children"][1]["children"][0]["children"][2]

    assert saved_interface["messages"] == [
        {
            "role": "user",
            "content": "Improve the authenticate method documentation.",
        },
        {
            "role": "assistant",
            "content": "Updated AuthService interface",
        },
    ]

    assert len(repository.saved) == 2


@pytest.mark.asyncio
async def test_send_message_passes_only_approved_nodes(
    repository: SpecificationRepositoryStub,
    auth_service: dict,
    participants: dict,
) -> None:
    auth_service["children"].append(
        {
            "id": "unapproved_field",
            "type": ComponentTypes.FIELD,
            "name": "Unapproved",
            "definition_path": [
                "participants",
                "participant",
                "unapproved",
            ],
            "value": {"content": "Unapproved"},
            "approved": False,
            "children": [],
            "messages": [],
        },
    )

    participants["children"].append(
        {
            "id": "unapproved_participant",
            "type": ComponentTypes.COMPONENT,
            "name": "Participant",
            "definition_path": ["participants", "participant"],
            "approved": False,
            "children": [
                {
                    "id": "unapproved_participant_fqn",
                    "type": ComponentTypes.FIELD,
                    "name": "FQN",
                    "definition_path": [
                        "participants",
                        "participant",
                        "fqn",
                    ],
                    "value": {
                        "content": "services.other.OtherService",
                    },
                    "approved": True,
                    "children": [],
                    "messages": [],
                },
            ],
        },
    )

    agent = AgentStub()
    command = SystemDesignSendMessageCommand(repository, agent)

    await command.execute(
        {
            "specification_id": "auth-service",
            "component_id": "auth_service_interface",
            "message": "Update interface",
        }
    )

    assert agent.received is not None

    approved_specification = agent.received["specification"]
    approved_participants = approved_specification["children"][1]

    assert [child["id"] for child in approved_participants["children"]] == [
        "auth_service",
        "user_repository",
        "authentication_error",
        "user_model",
    ]

    approved_auth_service = approved_participants["children"][0]

    assert [child["id"] for child in approved_auth_service["children"]] == [
        "auth_service_fqn",
        "auth_service_role",
        "auth_service_interface",
    ]


@pytest.mark.asyncio
async def test_send_message_rejects_unapproved_field(
    repository: SpecificationRepositoryStub,
    auth_service: dict,
) -> None:
    auth_service["children"][2]["approved"] = False
    agent = AgentStub()
    command = SystemDesignSendMessageCommand(repository, agent)

    result = await command.execute(
        {
            "specification_id": "auth-service",
            "component_id": "auth_service_interface",
            "message": "Update interface",
        }
    )

    assert result == {}
    assert agent.received is None
    assert auth_service["children"][2]["messages"] == []
    assert repository.saved == []


@pytest.mark.asyncio
async def test_send_message_rejects_component(
    repository: SpecificationRepositoryStub,
) -> None:
    agent = AgentStub()
    command = SystemDesignSendMessageCommand(repository, agent)

    result = await command.execute(
        {
            "specification_id": "auth-service",
            "component_id": "auth_service",
            "message": "Update participant",
        }
    )

    assert result == {}
    assert agent.received is None
    assert repository.saved == []


@pytest.mark.asyncio
async def test_send_message_rejects_unknown_component(
    repository: SpecificationRepositoryStub,
) -> None:
    agent = AgentStub()
    command = SystemDesignSendMessageCommand(repository, agent)

    result = await command.execute(
        {
            "specification_id": "auth-service",
            "component_id": "unknown",
            "message": "Update component",
        }
    )

    assert result == {}
    assert agent.received is None
    assert repository.saved == []


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "agent_result",
    [
        {},
        {"final": {}},
        {"final": {"value": {"content": "Updated"}}},
        {"final": {"message": "Updated"}},
    ],
)
async def test_send_message_rejects_incomplete_agent_result(
    repository: SpecificationRepositoryStub,
    auth_service: dict,
    agent_result: dict,
) -> None:
    agent = AgentStub(agent_result)
    command = SystemDesignSendMessageCommand(repository, agent)

    result = await command.execute(
        {
            "specification_id": "auth-service",
            "component_id": "auth_service_interface",
            "message": "Update interface",
        }
    )

    interface = auth_service["children"][2]

    assert result == {}
    assert interface["value"] == {"content": "class AuthService: ..."}
    assert interface["approved"] is True
    assert interface["messages"] == [
        {
            "role": "user",
            "content": "Update interface",
        },
    ]
    assert len(repository.saved) == 1


@pytest.mark.asyncio
async def test_send_message_returns_empty_dict_for_unknown_specification(
    repository: SpecificationRepositoryStub,
) -> None:
    agent = AgentStub()
    command = SystemDesignSendMessageCommand(repository, agent)

    result = await command.execute(
        {
            "specification_id": "unknown",
            "component_id": "auth_service_interface",
            "message": "Update interface",
        }
    )

    assert result == {}
    assert agent.received is None
    assert repository.saved == []


@pytest.mark.asyncio
async def test_preview_composes_specification(
    repository: SpecificationRepositoryStub,
    specification: dict,
) -> None:
    composer = ComposerStub(
        "# Auth Service\n\nImplement user authentication functionality.",
    )
    command = SystemDesignPreviewCommand(repository, composer)

    result = await command.execute(
        {
            "specification_id": "auth-service",
        }
    )

    assert result == {
        "markdown": ("# Auth Service\n\nImplement user authentication functionality."),
    }
    assert composer.received is specification


@pytest.mark.asyncio
async def test_preview_returns_empty_dict_for_unknown_specification(
    repository: SpecificationRepositoryStub,
) -> None:
    composer = ComposerStub()
    command = SystemDesignPreviewCommand(repository, composer)

    result = await command.execute(
        {
            "specification_id": "unknown",
        }
    )

    assert result == {}
    assert composer.received is None


@pytest.mark.asyncio
async def test_save_persists_specification(
    repository: SpecificationRepositoryStub,
    specification: dict,
) -> None:
    command = SystemDesignSaveCommand(repository)

    result = await command.execute(
        {
            "specification_id": "auth-service",
        }
    )

    assert result == {"saved": True}
    assert repository.saved == [
        ("auth-service", specification),
    ]


@pytest.mark.asyncio
async def test_save_returns_empty_dict_for_unknown_specification(
    repository: SpecificationRepositoryStub,
) -> None:
    command = SystemDesignSaveCommand(repository)

    result = await command.execute(
        {
            "specification_id": "unknown",
        }
    )

    assert result == {}
    assert repository.saved == []
