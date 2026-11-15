from __future__ import annotations

import json

import pytest

from internal.responseparsers.qwen import QwenResponseParser


@pytest.fixture
def parser() -> QwenResponseParser:
    return QwenResponseParser()


def test_parse_returns_response_with_existing_tool_calls_unchanged(
    parser: QwenResponseParser,
) -> None:
    response = {
        "content": "Some content",
        "tool_calls": [
            {
                "id": "call_existing",
                "type": "function",
                "function": {
                    "name": "READ",
                    "arguments": "{}",
                },
            }
        ],
    }

    result = parser.parse(response)

    assert result is response
    assert result["content"] == "Some content"
    assert result["tool_calls"][0]["id"] == "call_existing"


def test_parse_returns_response_without_tool_calls(
    parser: QwenResponseParser,
) -> None:
    response = {"content": "No tool calls"}

    result = parser.parse(response)

    assert result is response
    assert result == {"content": "No tool calls"}


def test_parse_returns_response_when_content_is_missing(
    parser: QwenResponseParser,
) -> None:
    response = {}

    assert parser.parse(response) is response


def test_parse_returns_response_when_content_is_empty(
    parser: QwenResponseParser,
) -> None:
    response = {"content": ""}

    assert parser.parse(response) is response


def test_parse_extracts_tool_call(
    parser: QwenResponseParser,
) -> None:
    response = {"content": ('<tool_call>{"name": "READ", "arguments": {"path": "src/main.py"}}</tool_call>')}

    result = parser.parse(response)

    assert result is response
    assert result["content"] is None
    assert len(result["tool_calls"]) == 1

    tool_call = result["tool_calls"][0]

    assert tool_call["type"] == "function"
    assert tool_call["function"]["name"] == "READ"
    assert json.loads(tool_call["function"]["arguments"]) == {
        "path": "src/main.py",
    }


def test_parse_extracts_multiple_tool_calls(
    parser: QwenResponseParser,
) -> None:
    response = {
        "content": (
            '<tool_call>{"name": "READ", "arguments": {"path": "a.py"}}'
            "</tool_call>\n"
            '<tool_call>{"name": "BASH", "arguments": {"command": "pytest"}}'
            "</tool_call>"
        )
    }

    result = parser.parse(response)

    assert result["content"] is None
    assert len(result["tool_calls"]) == 2

    assert result["tool_calls"][0]["function"]["name"] == "READ"
    assert json.loads(
        result["tool_calls"][0]["function"]["arguments"],
    ) == {"path": "a.py"}

    assert result["tool_calls"][1]["function"]["name"] == "BASH"
    assert json.loads(
        result["tool_calls"][1]["function"]["arguments"],
    ) == {"command": "pytest"}


def test_parse_preserves_text_outside_tool_calls(
    parser: QwenResponseParser,
) -> None:
    response = {
        "content": (
            "Reading the source file.\n"
            '<tool_call>{"name": "READ", "arguments": {"path": "main.py"}}'
            "</tool_call>\n"
            "I will analyze the result."
        )
    }

    result = parser.parse(response)

    assert result["content"] == ("Reading the source file.\n\nI will analyze the result.")
    assert len(result["tool_calls"]) == 1


def test_parse_strips_whitespace_around_tool_call(
    parser: QwenResponseParser,
) -> None:
    response = {
        "content": ('  \n  <tool_call>\n    {"name": "READ", "arguments": {"path": "main.py"}}\n  </tool_call>\n  ')
    }

    result = parser.parse(response)

    assert result["content"] is None
    assert len(result["tool_calls"]) == 1
    assert result["tool_calls"][0]["function"]["name"] == "READ"


def test_parse_supports_arguments_as_json_string(
    parser: QwenResponseParser,
) -> None:
    response = {"content": ('<tool_call>{"name": "READ", "arguments": "{\\"path\\": \\"main.py\\"}"}</tool_call>')}

    result = parser.parse(response)

    assert len(result["tool_calls"]) == 1
    assert json.loads(
        result["tool_calls"][0]["function"]["arguments"],
    ) == {"path": "main.py"}


def test_parse_supports_empty_arguments(
    parser: QwenResponseParser,
) -> None:
    response = {
        "content": '<tool_call>{"name": "READ"}</tool_call>',
    }

    result = parser.parse(response)

    assert len(result["tool_calls"]) == 1
    assert (
        json.loads(
            result["tool_calls"][0]["function"]["arguments"],
        )
        == {}
    )


def test_parse_preserves_unicode_arguments(
    parser: QwenResponseParser,
) -> None:
    response = {"content": ('<tool_call>{"name": "READ", "arguments": {"path": "задачи/обработка.py"}}</tool_call>')}

    result = parser.parse(response)

    arguments = result["tool_calls"][0]["function"]["arguments"]

    assert "задачи/обработка.py" in arguments
    assert json.loads(arguments) == {
        "path": "задачи/обработка.py",
    }


def test_parse_generates_unique_tool_call_ids(
    parser: QwenResponseParser,
) -> None:
    response = {
        "content": (
            '<tool_call>{"name": "READ", "arguments": {}}</tool_call>\n'
            '<tool_call>{"name": "BASH", "arguments": {}}</tool_call>'
        )
    }

    result = parser.parse(response)

    ids = [call["id"] for call in result["tool_calls"]]

    assert len(ids) == 2
    assert len(set(ids)) == 2
    assert all(call_id.startswith("call_") for call_id in ids)


@pytest.mark.parametrize(
    "invalid_call",
    [
        "not json",
        '{"name": "READ", "arguments": ',
        "null",
        "[]",
        '"string"',
        "123",
    ],
)
def test_parse_ignores_invalid_tool_call(
    parser: QwenResponseParser,
    invalid_call: str,
) -> None:
    response = {
        "content": f"<tool_call>{invalid_call}</tool_call>",
    }

    result = parser.parse(response)

    assert result is response
    assert result == {
        "content": f"<tool_call>{invalid_call}</tool_call>",
    }
    assert "tool_calls" not in result


@pytest.mark.parametrize(
    "call",
    [
        {"arguments": {}},
        {"name": None, "arguments": {}},
        {"name": 123, "arguments": {}},
        {"name": ["READ"], "arguments": {}},
        {"name": "READ", "arguments": []},
        {"name": "READ", "arguments": None},
        {"name": "READ", "arguments": 123},
    ],
)
def test_parse_ignores_tool_calls_with_invalid_fields(
    parser: QwenResponseParser,
    call: dict,
) -> None:
    response = {
        "content": f"<tool_call>{json.dumps(call)}</tool_call>",
    }

    result = parser.parse(response)

    assert result is response
    assert "tool_calls" not in result


def test_parse_ignores_tool_call_with_invalid_json_arguments(
    parser: QwenResponseParser,
) -> None:
    response = {"content": ('<tool_call>{"name": "READ", "arguments": "{invalid json}"}</tool_call>')}

    result = parser.parse(response)

    assert result is response
    assert "tool_calls" not in result


@pytest.mark.parametrize(
    "arguments",
    [
        "null",
        "[]",
        '"string"',
        "123",
        "true",
    ],
)
def test_parse_ignores_tool_call_when_string_arguments_are_not_objects(
    parser: QwenResponseParser,
    arguments: str,
) -> None:
    response = {"content": (f'<tool_call>{{"name": "READ", "arguments": {json.dumps(arguments)}}}</tool_call>')}

    result = parser.parse(response)

    assert result is response
    assert "tool_calls" not in result


def test_parse_keeps_valid_calls_and_ignores_invalid_calls(
    parser: QwenResponseParser,
) -> None:
    response = {
        "content": (
            '<tool_call>{"name": "READ", "arguments": {"path": "main.py"}}'
            "</tool_call>\n"
            "<tool_call>invalid json</tool_call>\n"
            '<tool_call>{"name": "BASH", "arguments": {"command": "pytest"}}'
            "</tool_call>"
        )
    }

    result = parser.parse(response)

    assert len(result["tool_calls"]) == 2
    assert [call["function"]["name"] for call in result["tool_calls"]] == ["READ", "BASH"]


def test_parse_removes_all_tool_call_blocks_when_at_least_one_is_valid(
    parser: QwenResponseParser,
) -> None:
    response = {
        "content": (
            "Start.\n"
            '<tool_call>{"name": "READ", "arguments": {}}</tool_call>\n'
            "<tool_call>invalid json</tool_call>\n"
            "End."
        )
    }

    result = parser.parse(response)

    assert len(result["tool_calls"]) == 1
    assert result["content"] == "Start.\n\n\nEnd."


def test_parse_does_not_modify_response_when_all_tool_calls_are_invalid(
    parser: QwenResponseParser,
) -> None:
    response = {"content": ("<tool_call>invalid json</tool_call>\n<tool_call>[]</tool_call>")}
    original_content = response["content"]

    result = parser.parse(response)

    assert result is response
    assert result["content"] == original_content
    assert "tool_calls" not in result
