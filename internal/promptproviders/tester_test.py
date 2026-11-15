import json

import pytest

from internal.promptproviders.tester import TesterAgentPromptProvider


@pytest.fixture
def provider():
    return TesterAgentPromptProvider(
        system_template="system template",
        user_template=(
            "Root: {root}\n"
            "Current Gherkin:\n{current_gherkin}\n"
            "Current Interfaces:\n{current_interfaces}\n"
            "Sequence:\n{sequence}\n"
            "Skills:\n{skills}"
        ),
        final_prompt="final prompt",
    )


def test_system_returns_system_template(provider):
    assert provider.system == "system template"


def test_final_user_returns_final_prompt(provider):
    assert provider.final_user == "final prompt"


def test_format_user_formats_root(provider):
    result = provider.format_user(
        root="/project",
        current_gherkin={
            "scenario": "Create user",
            "fqns": [],
            "given": [],
            "when": [],
            "then": [],
        },
        current_interfaces=[],
        sequence={},
        skills=[],
    )

    assert "Root: /project" in result


def test_format_user_formats_gherkin_scenario(provider):
    result = provider.format_user(
        root="/project",
        current_gherkin={
            "scenario": "Create user",
            "fqns": [
                "internal.services.UserService",
                "internal.repositories.UserRepository",
            ],
            "given": ["the user data is valid"],
            "when": ["the user is created"],
            "then": ["the user is saved"],
        },
        current_interfaces=[],
        sequence={},
        skills=[],
    )

    assert "## Scenario: Create user" in result
    assert "### FQNs" in result
    assert "- `internal.services.UserService`" in result
    assert "- `internal.repositories.UserRepository`" in result
    assert "### Gherkin" in result
    assert "Given the user data is valid" in result
    assert "When the user is created" in result
    assert "Then the user is saved" in result


def test_format_user_formats_interfaces(provider):
    result = provider.format_user(
        root="/project",
        current_gherkin={
            "scenario": "Create user",
            "fqns": [],
            "given": [],
            "when": [],
            "then": [],
        },
        current_interfaces=[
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

    assert "## Interface: `internal.services.UserService`" in result
    assert "Type: `target`" in result
    assert "Description: Manages users" in result
    assert "- Validate input" in result
    assert "- Save user" in result
    assert "Returns: User instance" in result
    assert "Language: python" in result
    assert "class UserService:" in result

    assert "## Interface: `internal.repositories.UserRepository`" in result
    assert "Type: `related`" in result
    assert "Description: Stores users" in result
    assert "Returns: _(none)_" in result
    assert "class UserRepository:" in result


def test_format_user_formats_sequence(provider):
    result = provider.format_user(
        root="/project",
        current_gherkin={
            "scenario": "Create user",
            "fqns": [],
            "given": [],
            "when": [],
            "then": [],
        },
        current_interfaces=[],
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
        current_gherkin={
            "scenario": "Create user",
            "fqns": [],
            "given": [],
            "when": [],
            "then": [],
        },
        current_interfaces=[],
        sequence={},
        skills=[
            {
                "name": "python-testing",
                "description": "Guidelines for Python testing",
            },
            {
                "name": "pytest",
                "description": "Pytest usage guidelines",
            },
        ],
    )

    assert "## Skill: python-testing" in result
    assert "Guidelines for Python testing" in result
    assert "## Skill: pytest" in result
    assert "Pytest usage guidelines" in result


def test_format_user_uses_none_for_empty_optional_sections(provider):
    result = provider.format_user(
        root="/project",
        current_gherkin={
            "scenario": "Create user",
            "fqns": [],
            "given": [],
            "when": [],
            "then": [],
        },
        current_interfaces=[],
        sequence={},
        skills=[],
    )

    assert "### FQNs\n_(none)_" in result
    assert "Current Interfaces:\n_(none)_" in result
    assert "Sequence:\n_(none)_" in result
    assert "Skills:\n_(none)_" in result


def test_parse_final_response_parses_plain_json(provider):
    expected = {
        "summary": "Test implemented",
        "target_file": "tests/test_user_service.py",
        "test_name": "test_create_user",
        "test_result_trace": "1 passed",
        "status": "PASSED",
        "files_changed": [
            {
                "file": "tests/test_user_service.py",
                "action": "created",
                "description": "Created user service test",
            }
        ],
    }

    result = provider.parse_final_response(json.dumps(expected))

    assert result == expected


def test_parse_final_response_parses_json_code_block(provider):
    expected = {
        "summary": "Test implemented",
        "target_file": "tests/test_user_service.py",
        "status": "PASSED",
    }
    response = f"```json\n{json.dumps(expected)}\n```"

    result = provider.parse_final_response(response)

    assert result == expected


def test_parse_final_response_parses_json_code_block_without_language(provider):
    expected = {
        "summary": "Test implemented",
        "status": "FAILED",
    }
    response = f"```\n{json.dumps(expected)}\n```"

    result = provider.parse_final_response(response)

    assert result == expected


def test_parse_final_response_parses_json_embedded_in_text(provider):
    expected = {
        "summary": "Test implemented",
        "status": "PASSED",
    }
    response = f"Test result:\n{json.dumps(expected)}\nEnd of result."

    result = provider.parse_final_response(response)

    assert result == expected


def test_parse_final_response_raises_value_error_when_json_is_missing(provider):
    with pytest.raises(ValueError, match="JSON object not found"):
        provider.parse_final_response("No JSON in this response")


def test_parse_final_response_raises_json_decode_error_for_invalid_json(provider):
    with pytest.raises(json.JSONDecodeError):
        provider.parse_final_response('{"status": invalid}')
