import json

import pytest
from jinja2 import Template

from promptprovider.promptprovider import PromptProvider


@pytest.fixture
def provider() -> PromptProvider:
    return PromptProvider(
        system=Template("System prompt"),
        user_template=Template("Task: {{ task }}\nSkills: {{ skills }}"),
        final=Template("Final response instructions"),
    )


def test_system_returns_rendered_template(
    provider: PromptProvider,
) -> None:
    assert provider.system == "System prompt"


def test_final_user_returns_rendered_template(
    provider: PromptProvider,
) -> None:
    assert provider.final_user == "Final response instructions"


def test_format_user_renders_context_and_skills(
    provider: PromptProvider,
) -> None:
    result = provider.format_user(
        context={"task": "Implement authentication"},
        skills=[{"name": "python", "description": "Python development"}],
    )

    assert result == (
        "Task: Implement authentication\nSkills: [{'name': 'python', 'description': 'Python development'}]"
    )


def test_format_user_renders_multiple_context_values() -> None:
    provider = PromptProvider(
        system=Template("System"),
        user_template=Template("{{ task }} | {{ language }} | {{ root }}"),
        final=Template("Final"),
    )

    result = provider.format_user(
        context={
            "task": "Authentication",
            "language": "Python",
            "root": "/project",
        },
        skills=[],
    )

    assert result == "Authentication | Python | /project"


def test_format_user_supports_empty_context_and_skills() -> None:
    provider = PromptProvider(
        system=Template("System"),
        user_template=Template("{{ skills }}"),
        final=Template("Final"),
    )

    assert provider.format_user({}, []) == "[]"


def test_parse_final_response(provider: PromptProvider) -> None:
    result = provider.parse_final_response('{"status": "success", "result": "completed"}')

    assert result == {
        "status": "success",
        "result": "completed",
    }


def test_parse_final_response_strips_whitespace(
    provider: PromptProvider,
) -> None:
    result = provider.parse_final_response('  \n {"status": "success"} \n  ')

    assert result == {"status": "success"}


def test_parse_final_response_with_json_code_fence(
    provider: PromptProvider,
) -> None:
    result = provider.parse_final_response('```json\n{"status": "success"}\n```')

    assert result == {"status": "success"}


def test_parse_final_response_with_plain_code_fence(
    provider: PromptProvider,
) -> None:
    result = provider.parse_final_response('```\n{"status": "success"}\n```')

    assert result == {"status": "success"}


@pytest.mark.parametrize(
    "response",
    [
        "",
        "not json",
        "{invalid json}",
        '{"status": "success"',
    ],
)
def test_parse_final_response_raises_json_decode_error(
    response: str,
) -> None:
    provider = PromptProvider(
        system=Template("System"),
        user_template=Template("User"),
        final=Template("Final"),
    )

    with pytest.raises(json.JSONDecodeError):
        provider.parse_final_response(response)


def test_parse_final_response_rejects_json_array(
    provider: PromptProvider,
) -> None:
    with pytest.raises(
        ValueError,
        match="Agent response must be a JSON object",
    ):
        provider.parse_final_response('[{"status": "success"}]')


@pytest.mark.parametrize(
    "response",
    [
        "[]",
        '"text"',
        "123",
        "true",
        "null",
    ],
)
def test_parse_final_response_rejects_non_object_json(
    provider: PromptProvider,
    response: str,
) -> None:
    with pytest.raises(
        ValueError,
        match="Agent response must be a JSON object",
    ):
        provider.parse_final_response(response)
