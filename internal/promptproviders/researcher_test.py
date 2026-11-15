import json

import pytest

from internal.promptproviders.researcher import ResearcherAgentPromptProvider


@pytest.fixture
def provider():
    return ResearcherAgentPromptProvider(
        system_template="system template",
        user_template=(
            "Root: {root}\n"
            "Tree: {tree}\n"
            "Task:\n{task}\n"
            "Participants:\n{participants}\n"
            "Interfaces:\n{participant_interfaces}\n"
            "Sequence:\n{sequence}\n"
            "Skills:\n{skills}"
        ),
        final_prompt="final prompt",
    )


def test_system_returns_system_template(provider):
    assert provider.system == "system template"


def test_final_user_returns_final_prompt(provider):
    assert provider.final_user == "final prompt"


def test_format_user_formats_task_and_project_data(provider):
    result = provider.format_user(
        root="/project",
        tree="project tree",
        task_id="001",
        goal="Implement feature",
        participants=[],
        sequence={},
        skills=[],
    )

    assert "Root: /project" in result
    assert "Tree: project tree" in result
    assert "ID: 001" in result
    assert "Goal: Implement feature" in result


def test_format_user_formats_participants(provider):
    result = provider.format_user(
        root="/project",
        tree="project tree",
        task_id="001",
        goal="Implement feature",
        participants=[
            {
                "fqn": "internal.services.UserService",
                "type": "target",
                "description": "Manages users",
                "steps": ["Validate input", "Save user"],
                "returns": "User instance",
                "interface": {
                    "language": "python",
                    "code": "class UserService:\n    def create(self): ...",
                },
            },
            {
                "fqn": "internal.repositories.UserRepository",
                "type": "related",
                "description": "Stores users",
                "steps": [],
                "returns": None,
                "interface": {
                    "language": "python",
                    "code": "class UserRepository:\n    def save(self): ...",
                },
            },
        ],
        sequence={},
        skills=[],
    )

    assert "internal.services.UserService" in result
    assert "Type: `target`" in result
    assert "Description: Manages users" in result
    assert "- Validate input" in result
    assert "- Save user" in result
    assert "Returns: User instance" in result

    assert "internal.repositories.UserRepository" in result
    assert "Type: `related`" in result
    assert "Description: Stores users" in result
    assert "Returns: _(none)_" in result

    assert "Language: python" in result
    assert "class UserService:" in result
    assert "class UserRepository:" in result


def test_format_user_formats_sequence(provider):
    result = provider.format_user(
        root="/project",
        tree="project tree",
        task_id="001",
        goal="Implement feature",
        participants=[],
        sequence={
            "language": "mermaid",
            "code": "A --> B",
        },
        skills=[],
    )

    assert "Language: mermaid" in result
    assert "A --> B" in result


def test_format_user_formats_skills(provider):
    result = provider.format_user(
        root="/project",
        tree="project tree",
        task_id="001",
        goal="Implement feature",
        participants=[],
        sequence={},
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
        tree="project tree",
        task_id="001",
        goal="Implement feature",
        participants=[],
        sequence={},
        skills=[],
    )

    assert result.count("_(none)_") == 4


def test_parse_final_response_parses_plain_json(provider):
    expected = {
        "summary": "Research completed",
        "findings": ["Finding 1", "Finding 2"],
    }

    result = provider.parse_final_response(json.dumps(expected))

    assert result == expected


def test_parse_final_response_parses_json_code_block(provider):
    expected = {
        "summary": "Research completed",
        "findings": ["Finding 1"],
    }
    response = f"```json\n{json.dumps(expected)}\n```"

    result = provider.parse_final_response(response)

    assert result == expected


def test_parse_final_response_parses_json_code_block_without_language(provider):
    expected = {"summary": "Research completed"}
    response = f"```\n{json.dumps(expected)}\n```"

    result = provider.parse_final_response(response)

    assert result == expected


def test_parse_final_response_parses_json_embedded_in_text(provider):
    expected = {"summary": "Research completed"}
    response = f"Research result:\n{json.dumps(expected)}\nEnd of result."

    result = provider.parse_final_response(response)

    assert result == expected


def test_parse_final_response_raises_value_error_when_json_is_missing(provider):
    with pytest.raises(ValueError, match="JSON object not found"):
        provider.parse_final_response("No JSON in this response")


def test_parse_final_response_raises_json_decode_error_for_invalid_json(provider):
    with pytest.raises(json.JSONDecodeError):
        provider.parse_final_response('{"summary": invalid}')
