from __future__ import annotations

import json

import pytest
from jinja2 import Template

from internal.promptprovider.promptprovider import PromptProvider


@pytest.fixture
def provider() -> PromptProvider:
    return PromptProvider(
        system=Template("System prompt"),
        user_template=Template(
            "Goal: {{ goal }}\nParticipants: {{ participants | join(', ') }}\nSkills: {{ skills | tojson }}"
        ),
        final=Template("Return a JSON object"),
    )


def test_system_renders_system_template(
    provider: PromptProvider,
) -> None:
    assert provider.system == "System prompt"


def test_final_user_renders_final_template(
    provider: PromptProvider,
) -> None:
    assert provider.final_user == "Return a JSON object"


def test_format_user_renders_context_and_skills(
    provider: PromptProvider,
) -> None:
    result = provider.format_user(
        context={
            "goal": "Implement checkout",
            "participants": ["Repository", "Service"],
        },
        skills=[
            {"name": "python", "description": "Python development"},
        ],
    )

    assert result == (
        "Goal: Implement checkout\n"
        "Participants: Repository, Service\n"
        'Skills: [{"description": "Python development", "name": "python"}]'
    )


def test_format_user_renders_empty_skills(
    provider: PromptProvider,
) -> None:
    result = provider.format_user(
        context={
            "goal": "Implement checkout",
            "participants": [],
        },
        skills=[],
    )

    assert result == ("Goal: Implement checkout\nParticipants: \nSkills: []")


def test_format_user_passes_context_as_template_variables() -> None:
    provider = PromptProvider(
        system=Template("System"),
        user_template=Template("{{ goal }} | {{ description }} | {{ skills | length }}"),
        final=Template("Final"),
    )

    result = provider.format_user(
        context={
            "goal": "Build API",
            "description": "REST API",
        },
        skills=[{"name": "python"}, {"name": "pytest"}],
    )

    assert result == "Build API | REST API | 2"


@pytest.mark.parametrize(
    ("response", "expected"),
    [
        ('{"summary": "Completed"}', {"summary": "Completed"}),
        (
            '{"summary": "Completed", "files": [], "notes": []}',
            {"summary": "Completed", "files": [], "notes": []},
        ),
        (
            '  {"summary": "Completed"}  ',
            {"summary": "Completed"},
        ),
    ],
)
def test_parse_final_response_returns_json_object(
    provider: PromptProvider,
    response: str,
    expected: dict,
) -> None:
    assert provider.parse_final_response(response) == expected


@pytest.mark.parametrize(
    "response",
    [
        '```json\n{"summary": "Completed"}\n```',
        '```\n{"summary": "Completed"}\n```',
        '  ```json\n{"summary": "Completed"}\n```  ',
    ],
)
def test_parse_final_response_parses_markdown_json(
    provider: PromptProvider,
    response: str,
) -> None:
    assert provider.parse_final_response(response) == {
        "summary": "Completed",
    }


def test_parse_final_response_preserves_nested_json(
    provider: PromptProvider,
) -> None:
    expected = {
        "summary": "Completed",
        "files": [
            {
                "path": "internal/service.py",
                "description": "Checkout service",
            },
        ],
        "notes": ["Implementation completed"],
    }

    assert provider.parse_final_response(json.dumps(expected)) == expected


@pytest.mark.parametrize(
    "response",
    [
        "",
        "not json",
        '{"summary": ',
        '{"summary": "Completed"',
    ],
)
def test_parse_final_response_raises_json_decode_error(
    provider: PromptProvider,
    response: str,
) -> None:
    with pytest.raises(json.JSONDecodeError):
        provider.parse_final_response(response)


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
