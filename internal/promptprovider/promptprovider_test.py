from __future__ import annotations

import json

import pytest
from jinja2 import Template

from internal.promptprovider import PromptProvider


@pytest.fixture
def provider() -> PromptProvider:
    return PromptProvider(
        system=Template("System prompt"),
        user_template=Template(
            "Goal: {{ goal }}\n"
            "Participant: {{ current_participant.fqn }}\n"
            "Skills: {% for skill in skills %}{{ skill.name }} {% endfor %}"
        ),
        final=Template("Return a JSON object."),
    )


def test_system_renders_system_template(provider: PromptProvider) -> None:
    assert provider.system == "System prompt"


def test_final_user_renders_final_template(provider: PromptProvider) -> None:
    assert provider.final_user == "Return a JSON object."


def test_format_user_renders_context_and_skills(
    provider: PromptProvider,
) -> None:
    context = {
        "goal": "Implement checkout",
        "current_participant": {"fqn": "services.CheckoutService"},
    }
    skills = [{"name": "python"}, {"name": "testing"}]

    result = provider.format_user(context, skills)

    assert result == ("Goal: Implement checkout\nParticipant: services.CheckoutService\nSkills: python testing ")


def test_format_user_renders_empty_skills(
    provider: PromptProvider,
) -> None:
    context = {
        "goal": "Implement checkout",
        "current_participant": {"fqn": "services.CheckoutService"},
    }

    result = provider.format_user(context, [])

    assert result == ("Goal: Implement checkout\nParticipant: services.CheckoutService\nSkills: ")


def test_format_user_renders_missing_optional_values() -> None:
    provider = PromptProvider(
        system=Template("System"),
        user_template=Template("{{ goal | default('No goal') }} {{ skills | length }}"),
        final=Template("Final"),
    )

    result = provider.format_user({}, [])

    assert result == "No goal 0"


def test_format_user_does_not_mutate_context(
    provider: PromptProvider,
) -> None:
    context = {
        "goal": "Implement checkout",
        "current_participant": {"fqn": "services.CheckoutService"},
    }
    original = context.copy()

    provider.format_user(context, [{"name": "python"}])

    assert context == original
    assert "skills" not in context


def test_parse_final_response_parses_json_object(
    provider: PromptProvider,
) -> None:
    response = '{"summary": "Completed", "notes": []}'

    assert provider.parse_final_response(response) == {
        "summary": "Completed",
        "notes": [],
    }


def test_parse_final_response_strips_surrounding_whitespace(
    provider: PromptProvider,
) -> None:
    response = '  \n {"summary": "Completed"} \n  '

    assert provider.parse_final_response(response) == {
        "summary": "Completed",
    }


def test_parse_final_response_parses_json_code_fence(
    provider: PromptProvider,
) -> None:
    response = """\
```json
{
    "summary": "Completed",
    "notes": []
}
```
"""

    assert provider.parse_final_response(response) == {
        "summary": "Completed",
        "notes": [],
    }


def test_parse_final_response_parses_untyped_code_fence(
    provider: PromptProvider,
) -> None:
    response = """\
```
{"summary": "Completed"}
```
"""

    assert provider.parse_final_response(response) == {
        "summary": "Completed",
    }


@pytest.mark.parametrize(
    "response",
    [
        "",
        "   ",
        "not json",
        '{"summary": "Completed"',
        "```json\nnot json\n```",
    ],
)
def test_parse_final_response_raises_for_invalid_json(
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


def test_parse_final_response_preserves_nested_json_values(
    provider: PromptProvider,
) -> None:
    response = json.dumps(
        {
            "summary": "Completed",
            "files": [
                {
                    "path": "checkout.py",
                    "content": "class CheckoutService:\n    pass\n",
                }
            ],
            "metadata": {"iterations": 2},
            "notes": ["Implemented", "Tested"],
        }
    )

    result = provider.parse_final_response(response)

    assert result == {
        "summary": "Completed",
        "files": [
            {
                "path": "checkout.py",
                "content": "class CheckoutService:\n    pass\n",
            }
        ],
        "metadata": {"iterations": 2},
        "notes": ["Implemented", "Tested"],
    }


def test_parse_final_response_preserves_unicode(
    provider: PromptProvider,
) -> None:
    response = '{"summary": "Реализация завершена"}'

    assert provider.parse_final_response(response) == {
        "summary": "Реализация завершена",
    }
