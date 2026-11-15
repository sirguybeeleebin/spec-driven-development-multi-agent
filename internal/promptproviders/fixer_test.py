import json
from pathlib import Path

import pytest

from internal.promptproviders.fixer import FixerAgentPromptProvider


@pytest.fixture
def provider():
    return FixerAgentPromptProvider(
        system_template="system template",
        user_template=(
            "Implementation file: {current_implementation_file}\n"
            "Implementation:\n{current_implementation}\n"
            "Test file: {current_test_file}\n"
            "Test:\n{current_test}\n"
            "Tester result:\n{tester_agent_result}\n"
            "Skills:\n{skills}"
        ),
        final_prompt="final prompt",
    )


def test_system_returns_system_template(provider):
    assert provider.system == "system template"


def test_final_user_returns_final_prompt(provider):
    assert provider.final_user == "final prompt"


def test_format_user_formats_file_paths_and_contents(provider):
    result = provider.format_user(
        current_implementation_file=Path("src/services/user.py"),
        current_implementation="class UserService:\n    pass",
        current_test_file=Path("tests/test_user.py"),
        current_test="def test_create_user():\n    assert True",
        tester_agent_result={"status": "FAILED"},
        skills=[],
    )

    assert "Implementation file: src/services/user.py" in result
    assert "class UserService:" in result
    assert "Test file: tests/test_user.py" in result
    assert "def test_create_user():" in result


def test_format_user_formats_tester_result_as_json(provider):
    tester_agent_result = {
        "summary": "Test failed",
        "target_file": "tests/test_user.py",
        "test_name": "test_create_user",
        "test_result_trace": "AssertionError",
        "status": "FAILED",
    }

    result = provider.format_user(
        current_implementation_file=Path("src/services/user.py"),
        current_implementation="implementation",
        current_test_file=Path("tests/test_user.py"),
        current_test="test",
        tester_agent_result=tester_agent_result,
        skills=[],
    )

    expected = json.dumps(
        tester_agent_result,
        ensure_ascii=False,
        indent=2,
    )

    assert expected in result


def test_format_user_formats_skills(provider):
    result = provider.format_user(
        current_implementation_file=Path("src/services/user.py"),
        current_implementation="implementation",
        current_test_file=Path("tests/test_user.py"),
        current_test="test",
        tester_agent_result={},
        skills=[
            {
                "name": "python-testing",
                "description": "Guidelines for Python testing",
            },
            {
                "name": "debugging",
                "description": "Debugging guidelines",
            },
        ],
    )

    assert "## Skill: python-testing" in result
    assert "Guidelines for Python testing" in result
    assert "## Skill: debugging" in result
    assert "Debugging guidelines" in result


def test_format_user_uses_none_for_empty_implementation_and_test(provider):
    result = provider.format_user(
        current_implementation_file=Path("src/services/user.py"),
        current_implementation="",
        current_test_file=Path("tests/test_user.py"),
        current_test="",
        tester_agent_result={},
        skills=[],
    )

    assert "Implementation:\n_(none)_" in result
    assert "Test:\n_(none)_" in result
    assert "Skills:\n_(none)_" in result


def test_format_user_accepts_string_paths(provider):
    result = provider.format_user(
        current_implementation_file=Path("src/services/user.py"),
        current_implementation="implementation",
        current_test_file=Path("tests/test_user.py"),
        current_test="test",
        tester_agent_result={},
        skills=[],
    )

    assert "Implementation file: src/services/user.py" in result
    assert "Test file: tests/test_user.py" in result


def test_parse_final_response_parses_plain_json(provider):
    expected = {
        "summary": "Fix applied",
        "files_changed": [
            {
                "file": "src/services/user.py",
                "description": "Fixed user creation",
            }
        ],
    }

    result = provider.parse_final_response(json.dumps(expected))

    assert result == expected


def test_parse_final_response_parses_json_code_block(provider):
    expected = {
        "summary": "Fix applied",
        "files_changed": [],
    }
    response = f"```json\n{json.dumps(expected)}\n```"

    result = provider.parse_final_response(response)

    assert result == expected


def test_parse_final_response_parses_json_code_block_without_language(provider):
    expected = {"summary": "Fix applied"}
    response = f"```\n{json.dumps(expected)}\n```"

    result = provider.parse_final_response(response)

    assert result == expected


def test_parse_final_response_parses_json_embedded_in_text(provider):
    expected = {"summary": "Fix applied"}
    response = f"Fixer result:\n{json.dumps(expected)}\nEnd of result."

    result = provider.parse_final_response(response)

    assert result == expected


def test_parse_final_response_raises_value_error_when_json_is_missing(provider):
    with pytest.raises(ValueError, match="JSON object not found"):
        provider.parse_final_response("No JSON in this response")


def test_parse_final_response_raises_json_decode_error_for_invalid_json(provider):
    with pytest.raises(json.JSONDecodeError):
        provider.parse_final_response('{"summary": invalid}')
