import json

import pytest

from internal.promptproviders.task_section import TaskSectionPromptProvider


@pytest.fixture
def provider():
    return TaskSectionPromptProvider(
        system_template="system template",
        user_template=("Task ID: {task_id}\nSection: {section}\nComment: {comment}\nContent:\n{content}"),
        final_prompt="final prompt",
    )


def test_system_returns_system_template(provider):
    assert provider.system == "system template"


def test_final_user_returns_final_prompt(provider):
    assert provider.final_user == "final prompt"


def test_format_user_formats_all_fields(provider):
    result = provider.format_user(
        task_id="001",
        section="Goal",
        comment="Update the task goal",
        content="Implement user registration",
    )

    assert result == (
        "Task ID: 001\nSection: Goal\nComment: Update the task goal\nContent:\nImplement user registration"
    )


def test_format_user_uses_none_for_empty_comment(provider):
    result = provider.format_user(
        task_id="001",
        section="Goal",
        comment="",
        content="Implement user registration",
    )

    assert "Comment: _(none)_" in result


def test_format_user_uses_none_for_empty_content(provider):
    result = provider.format_user(
        task_id="001",
        section="Goal",
        comment="Update the task goal",
        content="",
    )

    assert "Content:\n_(none)_" in result


def test_format_user_uses_none_for_empty_comment_and_content(provider):
    result = provider.format_user(
        task_id="001",
        section="Goal",
        comment="",
        content="",
    )

    assert "Comment: _(none)_" in result
    assert "Content:\n_(none)_" in result


def test_parse_final_response_parses_plain_json(provider):
    expected = {
        "status": "updated",
        "task_id": "001",
        "section": "Goal",
        "content": "Implement user registration",
    }

    result = provider.parse_final_response(json.dumps(expected))

    assert result == expected


def test_parse_final_response_parses_json_code_block(provider):
    expected = {
        "status": "updated",
        "section": "Goal",
    }
    response = f"```json\n{json.dumps(expected)}\n```"

    result = provider.parse_final_response(response)

    assert result == expected


def test_parse_final_response_parses_json_code_block_without_language(provider):
    expected = {
        "status": "updated",
        "section": "Participants",
    }
    response = f"```\n{json.dumps(expected)}\n```"

    result = provider.parse_final_response(response)

    assert result == expected


def test_parse_final_response_parses_json_embedded_in_text(provider):
    expected = {
        "status": "updated",
        "section": "Sequence",
    }
    response = f"Update result:\n{json.dumps(expected)}\nEnd of result."

    result = provider.parse_final_response(response)

    assert result == expected


def test_parse_final_response_raises_value_error_when_json_is_missing(provider):
    with pytest.raises(ValueError, match="JSON object not found"):
        provider.parse_final_response("No JSON in this response")


def test_parse_final_response_raises_json_decode_error_for_invalid_json(provider):
    with pytest.raises(json.JSONDecodeError):
        provider.parse_final_response('{"status": invalid}')
