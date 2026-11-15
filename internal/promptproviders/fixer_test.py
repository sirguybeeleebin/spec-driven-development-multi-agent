import json

import pytest

from internal.promptproviders.fixer import FixerAgentPromptProvider


@pytest.fixture
def provider() -> FixerAgentPromptProvider:
    return FixerAgentPromptProvider(
        system_template="System prompt",
        user_template=(
            "Implementation file: {current_implementation_file}\n"
            "Implementation: {current_implementation}\n"
            "Test file: {current_test_file}\n"
            "Test: {current_test}\n"
            "Tester result: {tester_agent_result}\n"
            "Skills:\n{skills}"
        ),
        final_prompt="Final prompt",
    )


@pytest.fixture
def context() -> dict:
    return {
        "current_implementation_file": "src/service.py",
        "current_implementation": "def execute():\n    return True",
        "current_test_file": "tests/test_service.py",
        "current_test": "def test_execute():\n    assert execute()",
        "tester_agent_result": {
            "status": "failed",
            "reason": "Expected False, got True",
        },
    }


def test_system_returns_system_template(
    provider: FixerAgentPromptProvider,
) -> None:
    assert provider.system == "System prompt"


def test_final_user_returns_final_prompt(
    provider: FixerAgentPromptProvider,
) -> None:
    assert provider.final_user == "Final prompt"


def test_format_user_includes_context(
    provider: FixerAgentPromptProvider,
    context: dict,
) -> None:
    result = provider.format_user(
        context=context,
        skills=[],
    )

    assert "src/service.py" in result
    assert "def execute():" in result
    assert "tests/test_service.py" in result
    assert "def test_execute():" in result
    assert '"status": "failed"' in result
    assert '"reason": "Expected False, got True"' in result


def test_format_user_serializes_tester_result_dict(
    provider: FixerAgentPromptProvider,
    context: dict,
) -> None:
    result = provider.format_user(
        context=context,
        skills=[],
    )

    expected = json.dumps(
        context["tester_agent_result"],
        ensure_ascii=False,
        indent=2,
    )

    assert expected in result


def test_format_user_preserves_tester_result_string(
    provider: FixerAgentPromptProvider,
    context: dict,
) -> None:
    context["tester_agent_result"] = "Test execution failed"

    result = provider.format_user(
        context=context,
        skills=[],
    )

    assert "Test execution failed" in result


@pytest.mark.parametrize(
    "field",
    [
        "current_implementation_file",
        "current_implementation",
        "current_test_file",
        "current_test",
    ],
)
@pytest.mark.parametrize("value", [None, ""])
def test_format_user_replaces_empty_context_values(
    provider: FixerAgentPromptProvider,
    context: dict,
    field: str,
    value: str | None,
) -> None:
    context[field] = value

    result = provider.format_user(
        context=context,
        skills=[],
    )

    assert "_(none)_" in result


def test_format_user_formats_skills(
    provider: FixerAgentPromptProvider,
    context: dict,
) -> None:
    skills = [
        {
            "name": "python-testing",
            "description": "Write reliable pytest tests.",
        },
        {
            "name": "debugging",
            "description": "Find and fix root causes.",
        },
    ]

    result = provider.format_user(
        context=context,
        skills=skills,
    )

    assert "## Skill: python-testing" in result
    assert "Write reliable pytest tests." in result
    assert "## Skill: debugging" in result
    assert "Find and fix root causes." in result


def test_format_user_without_skills_uses_none(
    provider: FixerAgentPromptProvider,
    context: dict,
) -> None:
    result = provider.format_user(
        context=context,
        skills=[],
    )

    assert "Skills:\n_(none)_" in result


def test_parse_final_response_parses_plain_json(
    provider: FixerAgentPromptProvider,
) -> None:
    expected = {
        "status": "fixed",
        "failure_source": "implementation",
    }

    result = provider.parse_final_response(
        json.dumps(expected),
    )

    assert result == expected


def test_parse_final_response_parses_json_with_surrounding_text(
    provider: FixerAgentPromptProvider,
) -> None:
    expected = {
        "status": "fixed",
        "failure_source": "test",
    }

    response = f"Here is the result:\n{json.dumps(expected)}\nEnd of response."

    result = provider.parse_final_response(response)

    assert result == expected


def test_parse_final_response_parses_markdown_json_block(
    provider: FixerAgentPromptProvider,
) -> None:
    expected = {
        "status": "blocked",
        "reason": "Unable to reproduce failure",
    }

    response = f"```json\n{json.dumps(expected)}\n```"

    result = provider.parse_final_response(response)

    assert result == expected


def test_parse_final_response_parses_json_with_nested_objects(
    provider: FixerAgentPromptProvider,
) -> None:
    expected = {
        "status": "fixed",
        "test_rerun": {
            "executed": True,
            "passed": True,
        },
        "files_changed": [
            {
                "file": "src/service.py",
                "description": "Fixed implementation",
            },
        ],
    }

    response = f"Result:\n{json.dumps(expected)}"

    result = provider.parse_final_response(response)

    assert result == expected


def test_parse_final_response_skips_invalid_json_before_valid_object(
    provider: FixerAgentPromptProvider,
) -> None:
    expected = {
        "status": "fixed",
    }

    response = f"Invalid JSON: {{invalid}}\nValid JSON: {json.dumps(expected)}"

    result = provider.parse_final_response(response)

    assert result == expected


@pytest.mark.parametrize(
    "response",
    [
        "",
        "No JSON in this response",
        "{invalid json}",
        "[]",
        '"string"',
        "123",
        "null",
    ],
)
def test_parse_final_response_raises_when_json_object_not_found(
    provider: FixerAgentPromptProvider,
    response: str,
) -> None:
    with pytest.raises(
        ValueError,
        match="JSON object not found in final response",
    ):
        provider.parse_final_response(response)


def test_parse_final_response_returns_first_valid_json_object(
    provider: FixerAgentPromptProvider,
) -> None:
    expected = {"status": "fixed"}
    response = f'{json.dumps(expected)}\n{{"status": "blocked"}}'

    result = provider.parse_final_response(response)

    assert result == expected
