import json

import pytest

from internal.promptproviders.implementer import ImplementerAgentPromptProvider


@pytest.fixture
def provider():
    return ImplementerAgentPromptProvider(
        system_template="system template",
        user_template=(
            "Root: {root}\n"
            "Goal: {goal}\n"
            "Current FQN: {current_fqn}\n"
            "Current Interface: {current_interface}\n"
            "Related Interfaces:\n{related_interfaces}\n"
            "Sequence:\n{sequence}\n"
            "Constitution:\n{constitution}\n"
            "Researcher Results:\n{researcher_agent_results}\n"
            "Skills:\n{skills}"
        ),
        final_prompt="final prompt",
    )


def test_system_returns_system_template(provider):
    assert provider.system == "system template"


def test_final_user_returns_final_prompt(provider):
    assert provider.final_user == "final prompt"


def test_format_user_formats_basic_fields(provider):
    result = provider.format_user(
        root="/project",
        goal="Implement user service",
        current_fqn="internal.services.UserService",
        current_interface={
            "language": "python",
            "code": "class UserService: ...",
        },
        related_interfaces=[],
        sequence={},
        constitution="Project constitution",
        researcher_agent_results={},
        skills=[],
    )

    assert "Root: /project" in result
    assert "Goal: Implement user service" in result
    assert "Current FQN: internal.services.UserService" in result
    assert "Current Interface:" in result
    assert "class UserService: ..." in result
    assert "Constitution:\nProject constitution" in result


def test_format_user_formats_related_interfaces(provider):
    result = provider.format_user(
        root="/project",
        goal="Implement user service",
        current_fqn="internal.services.UserService",
        current_interface={"language": "python", "code": "class UserService: ..."},
        related_interfaces=[
            {
                "fqn": "internal.repositories.UserRepository",
                "type": "related",
                "description": "Stores users",
                "steps": ["Save user", "Find user"],
                "returns": "User instance",
                "interface": {
                    "language": "python",
                    "code": "class UserRepository: ...",
                },
            },
            {
                "fqn": "internal.models.User",
                "type": "related",
                "description": "Represents a user",
                "steps": [],
                "returns": None,
                "interface": {
                    "language": "python",
                    "code": "class User: ...",
                },
            },
        ],
        sequence={},
        constitution="Project constitution",
        researcher_agent_results={},
        skills=[],
    )

    assert "internal.repositories.UserRepository" in result
    assert "Type: `related`" in result
    assert "Description: Stores users" in result
    assert "- Save user" in result
    assert "- Find user" in result
    assert "Returns: User instance" in result
    assert "Language: python" in result
    assert "class UserRepository: ..." in result

    assert "internal.models.User" in result
    assert "Description: Represents a user" in result
    assert "Returns: _ (none) _" in result
    assert "class User: ..." in result


def test_format_user_formats_sequence(provider):
    result = provider.format_user(
        root="/project",
        goal="Implement user service",
        current_fqn="internal.services.UserService",
        current_interface={"language": "python", "code": "class UserService: ..."},
        related_interfaces=[],
        sequence={
            "language": "mermaid",
            "code": "A --> B",
        },
        constitution="Project constitution",
        researcher_agent_results={},
        skills=[],
    )

    assert "Language: mermaid" in result
    assert "A --> B" in result


def test_format_user_formats_researcher_results_as_json(provider):
    researcher_results = {
        "summary": "Research completed",
        "findings": ["Finding 1", "Finding 2"],
        "details": {"language": "Python"},
    }

    result = provider.format_user(
        root="/project",
        goal="Implement user service",
        current_fqn="internal.services.UserService",
        current_interface={"language": "python", "code": "class UserService: ..."},
        related_interfaces=[],
        sequence={},
        constitution="Project constitution",
        researcher_agent_results=researcher_results,
        skills=[],
    )

    expected = json.dumps(
        researcher_results,
        ensure_ascii=False,
        indent=2,
    )

    assert expected in result


def test_format_user_formats_skills(provider):
    result = provider.format_user(
        root="/project",
        goal="Implement user service",
        current_fqn="internal.services.UserService",
        current_interface={"language": "python", "code": "class UserService: ..."},
        related_interfaces=[],
        sequence={},
        constitution="Project constitution",
        researcher_agent_results={},
        skills=[
            {
                "name": "python-testing",
                "description": "Guidelines for Python testing",
            },
            {
                "name": "clean-code",
                "description": "Clean code guidelines",
            },
        ],
    )

    assert "### python-testing" in result
    assert "Guidelines for Python testing" in result
    assert "### clean-code" in result
    assert "Clean code guidelines" in result


def test_format_user_uses_none_for_empty_optional_sections(provider):
    result = provider.format_user(
        root="/project",
        goal="Implement user service",
        current_fqn="internal.services.UserService",
        current_interface={"language": "python", "code": "class UserService: ..."},
        related_interfaces=[],
        sequence={},
        constitution="Project constitution",
        researcher_agent_results={},
        skills=[],
    )

    assert "Related Interfaces:\n_(none)_" in result
    assert "Sequence:\n_(none)_" in result
    assert "Skills:\n_(none)_" in result


def test_parse_final_response_parses_plain_json(provider):
    expected = {
        "status": "implemented",
        "fqn": "internal.services.UserService",
        "target_file": "internal/services/user.py",
        "summary": "Implemented user service",
        "files_changed": [],
        "limitations": [],
    }

    result = provider.parse_final_response(json.dumps(expected))

    assert result == expected


def test_parse_final_response_parses_json_code_block(provider):
    expected = {
        "status": "implemented",
        "fqn": "internal.services.UserService",
        "target_file": "internal/services/user.py",
    }
    response = f"```json\n{json.dumps(expected)}\n```"

    result = provider.parse_final_response(response)

    assert result == expected


def test_parse_final_response_parses_json_code_block_without_language(provider):
    expected = {"status": "blocked", "limitations": ["Missing dependency"]}
    response = f"```\n{json.dumps(expected)}\n```"

    result = provider.parse_final_response(response)

    assert result == expected


def test_parse_final_response_parses_json_embedded_in_text(provider):
    expected = {"status": "implemented", "target_file": "internal/services/user.py"}
    response = f"Implementation result:\n{json.dumps(expected)}\nEnd of result."

    result = provider.parse_final_response(response)

    assert result == expected


def test_parse_final_response_raises_value_error_when_json_is_missing(provider):
    with pytest.raises(ValueError, match="JSON object not found"):
        provider.parse_final_response("No JSON in this response")


def test_parse_final_response_raises_json_decode_error_for_invalid_json(provider):
    with pytest.raises(json.JSONDecodeError):
        provider.parse_final_response('{"status": invalid}')
