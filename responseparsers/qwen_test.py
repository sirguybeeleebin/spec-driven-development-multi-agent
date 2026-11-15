import json

import pytest

from responseparsers.qwen import QwenResponseParser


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
                "id": "call-1",
                "type": "function",
                "function": {
                    "name": "read_file",
                    "arguments": '{"path": "README.md"}',
                },
            },
        ],
    }

    result = parser.parse(response)

    assert result is response
    assert result["tool_calls"] == response["tool_calls"]
    assert result["content"] == "Some content"


def test_parse_returns_response_without_tool_calls(
    parser: QwenResponseParser,
) -> None:
    response = {"content": "Hello"}

    result = parser.parse(response)

    assert result is response
    assert result == {"content": "Hello"}


@pytest.mark.parametrize(
    "content",
    [
        None,
        "",
        "   ",
        "Hello, world!",
    ],
)
def test_parse_returns_response_without_content_tool_calls(
    parser: QwenResponseParser,
    content: str | None,
) -> None:
    response = {"content": content}

    assert parser.parse(response) is response
    assert response == {"content": content}


def test_parse_extracts_single_tool_call(
    parser: QwenResponseParser,
) -> None:
    response = {
        "content": ('<tool_call>{"name": "read_file", "arguments": {"path": "README.md"}}</tool_call>'),
    }

    result = parser.parse(response)

    assert result is response
    assert result["content"] is None
    assert len(result["tool_calls"]) == 1

    tool_call = result["tool_calls"][0]

    assert tool_call["type"] == "function"
    assert tool_call["id"].startswith("call_")
    assert tool_call["function"] == {
        "name": "read_file",
        "arguments": '{"path": "README.md"}',
    }


def test_parse_extracts_tool_call_with_string_arguments(
    parser: QwenResponseParser,
) -> None:
    response = {
        "content": ('<tool_call>{"name": "read_file", "arguments": "{\\"path\\": \\"README.md\\"}"}</tool_call>'),
    }

    result = parser.parse(response)

    assert result["tool_calls"][0]["function"] == {
        "name": "read_file",
        "arguments": '{"path": "README.md"}',
    }


def test_parse_extracts_multiple_tool_calls(
    parser: QwenResponseParser,
) -> None:
    response = {
        "content": (
            '<tool_call>{"name": "read_file", '
            '"arguments": {"path": "README.md"}}</tool_call>\n'
            '<tool_call>{"name": "write_file", '
            '"arguments": {"path": "output.txt", "content": "Hello"}}</tool_call>'
        ),
    }

    result = parser.parse(response)

    assert result["content"] is None
    assert len(result["tool_calls"]) == 2

    assert result["tool_calls"][0]["function"] == {
        "name": "read_file",
        "arguments": '{"path": "README.md"}',
    }
    assert result["tool_calls"][1]["function"] == {
        "name": "write_file",
        "arguments": '{"path": "output.txt", "content": "Hello"}',
    }


def test_parse_generates_unique_tool_call_ids(
    parser: QwenResponseParser,
) -> None:
    response = {
        "content": (
            '<tool_call>{"name": "first", "arguments": {}}</tool_call>'
            '<tool_call>{"name": "second", "arguments": {}}</tool_call>'
        ),
    }

    result = parser.parse(response)

    ids = [call["id"] for call in result["tool_calls"]]

    assert len(ids) == 2
    assert len(set(ids)) == 2
    assert all(call_id.startswith("call_") for call_id in ids)


def test_parse_preserves_text_around_tool_call(
    parser: QwenResponseParser,
) -> None:
    response = {
        "content": ('Before the call.\n<tool_call>{"name": "read_file", "arguments": {}}</tool_call>\nAfter the call.'),
    }

    result = parser.parse(response)

    assert result["content"] == "Before the call.\n\nAfter the call."
    assert len(result["tool_calls"]) == 1


def test_parse_strips_remaining_content(
    parser: QwenResponseParser,
) -> None:
    response = {
        "content": ('  <tool_call>{"name": "read_file", "arguments": {}}</tool_call>    Done.  '),
    }

    result = parser.parse(response)

    assert result["content"] == "Done."


def test_parse_skips_invalid_json(
    parser: QwenResponseParser,
) -> None:
    response = {
        "content": (
            '<tool_call>invalid json</tool_call>\n<tool_call>{"name": "read_file", "arguments": {}}</tool_call>'
        ),
    }

    result = parser.parse(response)

    assert len(result["tool_calls"]) == 1
    assert result["tool_calls"][0]["function"]["name"] == "read_file"


@pytest.mark.parametrize(
    "call",
    [
        [],
        None,
        "string",
        123,
        True,
    ],
)
def test_parse_skips_non_object_tool_calls(
    parser: QwenResponseParser,
    call: object,
) -> None:
    response = {
        "content": f"<tool_call>{json.dumps(call)}</tool_call>",
    }

    result = parser.parse(response)

    assert result is response
    assert "tool_calls" not in result


@pytest.mark.parametrize(
    "call",
    [
        {"arguments": {}},
        {"name": 123, "arguments": {}},
        {"name": None, "arguments": {}},
        {"name": "read_file", "arguments": []},
        {"name": "read_file", "arguments": None},
        {"name": "read_file", "arguments": 123},
        {"name": "read_file", "arguments": "invalid json"},
        {"name": "read_file", "arguments": "[]"},
        {"name": "read_file", "arguments": "null"},
    ],
)
def test_parse_skips_invalid_tool_call_fields(
    parser: QwenResponseParser,
    call: dict,
) -> None:
    response = {
        "content": f"<tool_call>{json.dumps(call)}</tool_call>",
    }

    result = parser.parse(response)

    assert result is response
    assert "tool_calls" not in result


def test_parse_skips_invalid_call_and_preserves_content(
    parser: QwenResponseParser,
) -> None:
    response = {
        "content": ("Before.\n<tool_call>invalid json</tool_call>\nAfter."),
    }

    result = parser.parse(response)

    assert result is response
    assert result["content"] == response["content"]
    assert "tool_calls" not in result


def test_parse_removes_all_tool_call_blocks_when_one_is_valid(
    parser: QwenResponseParser,
) -> None:
    response = {
        "content": (
            '<tool_call>{"name": "read_file", "arguments": {}}</tool_call>\n<tool_call>invalid json</tool_call>'
        ),
    }

    result = parser.parse(response)

    assert result["content"] is None
    assert len(result["tool_calls"]) == 1


def test_parse_serializes_unicode_arguments(
    parser: QwenResponseParser,
) -> None:
    response = {
        "content": ('<tool_call>{"name": "write_file", "arguments": {"content": "Привет, мир!"}}</tool_call>'),
    }

    result = parser.parse(response)

    assert result["tool_calls"][0]["function"]["arguments"] == ('{"content": "Привет, мир!"}')


def test_parse_preserves_other_response_fields(
    parser: QwenResponseParser,
) -> None:
    response = {
        "id": "response-1",
        "role": "assistant",
        "content": ('<tool_call>{"name": "read_file", "arguments": {}}</tool_call>'),
        "model": "qwen",
    }

    result = parser.parse(response)

    assert result["id"] == "response-1"
    assert result["role"] == "assistant"
    assert result["model"] == "qwen"
    assert result["content"] is None
    assert len(result["tool_calls"]) == 1


def test_parse_does_not_mutate_response_without_valid_tool_calls(
    parser: QwenResponseParser,
) -> None:
    response = {
        "content": "<tool_call>invalid json</tool_call>",
        "id": "response-1",
    }
    original = response.copy()

    result = parser.parse(response)

    assert result is response
    assert response == original
