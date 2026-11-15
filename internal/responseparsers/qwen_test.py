from __future__ import annotations

import json
from typing import Any
from unittest.mock import patch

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
                    "name": "read_file",
                    "arguments": '{"path": "main.py"}',
                },
            },
        ],
    }

    result = parser.parse(response)

    assert result is response
    assert result["content"] == "Some content"
    assert result["tool_calls"] == response["tool_calls"]


@pytest.mark.parametrize(
    "response",
    [
        {},
        {"content": None},
        {"content": ""},
        {"content": "Plain text response"},
    ],
)
def test_parse_returns_response_without_tool_calls(
    parser: QwenResponseParser,
    response: dict[str, Any],
) -> None:
    assert parser.parse(response) is response


def test_parse_converts_tool_call(
    parser: QwenResponseParser,
) -> None:
    response = {
        "content": ('<tool_call>{"name": "read_file", "arguments": {"path": "main.py"}}</tool_call>'),
    }

    result = parser.parse(response)

    assert result is response
    assert result["content"] is None
    assert len(result["tool_calls"]) == 1

    tool_call = result["tool_calls"][0]

    assert tool_call["type"] == "function"
    assert tool_call["function"]["name"] == "read_file"
    assert json.loads(tool_call["function"]["arguments"]) == {
        "path": "main.py",
    }


def test_parse_converts_string_arguments(
    parser: QwenResponseParser,
) -> None:
    response = {
        "content": ('<tool_call>{"name": "read_file", "arguments": "{\\"path\\": \\"main.py\\"}"}</tool_call>'),
    }

    result = parser.parse(response)

    assert len(result["tool_calls"]) == 1
    assert json.loads(
        result["tool_calls"][0]["function"]["arguments"],
    ) == {"path": "main.py"}


def test_parse_uses_empty_arguments_by_default(
    parser: QwenResponseParser,
) -> None:
    response = {
        "content": '<tool_call>{"name": "get_status"}</tool_call>',
    }

    result = parser.parse(response)

    assert len(result["tool_calls"]) == 1
    assert (
        json.loads(
            result["tool_calls"][0]["function"]["arguments"],
        )
        == {}
    )


def test_parse_preserves_text_outside_tool_calls(
    parser: QwenResponseParser,
) -> None:
    response = {
        "content": ('Before\n<tool_call>{"name": "get_status"}</tool_call>\nAfter'),
    }

    result = parser.parse(response)

    assert result["content"] == "Before\n\nAfter"
    assert len(result["tool_calls"]) == 1


def test_parse_converts_multiple_tool_calls(
    parser: QwenResponseParser,
) -> None:
    response = {
        "content": (
            '<tool_call>{"name": "read_file", '
            '"arguments": {"path": "main.py"}}</tool_call>\n'
            '<tool_call>{"name": "write_file", '
            '"arguments": {"path": "main.py", "content": "code"}}</tool_call>'
        ),
    }

    result = parser.parse(response)

    assert len(result["tool_calls"]) == 2
    assert [call["function"]["name"] for call in result["tool_calls"]] == ["read_file", "write_file"]

    assert [json.loads(call["function"]["arguments"]) for call in result["tool_calls"]] == [
        {"path": "main.py"},
        {"path": "main.py", "content": "code"},
    ]


@pytest.mark.parametrize(
    "tool_call",
    [
        "invalid json",
        "[]",
        "null",
        '"text"',
        "123",
        '{"arguments": {}}',
        '{"name": 123, "arguments": {}}',
        '{"name": "read_file", "arguments": []}',
        '{"name": "read_file", "arguments": "invalid json"}',
        '{"name": "read_file", "arguments": null}',
    ],
)
def test_parse_ignores_invalid_tool_calls(
    parser: QwenResponseParser,
    tool_call: str,
) -> None:
    response = {
        "content": f"<tool_call>{tool_call}</tool_call>",
    }

    result = parser.parse(response)

    assert result is response
    assert "tool_calls" not in result
    assert result["content"] == response["content"]


def test_parse_ignores_invalid_calls_and_converts_valid_calls(
    parser: QwenResponseParser,
) -> None:
    response = {
        "content": (
            "<tool_call>invalid json</tool_call>\n"
            '<tool_call>{"name": "read_file", '
            '"arguments": {"path": "main.py"}}</tool_call>'
        ),
    }

    result = parser.parse(response)

    assert len(result["tool_calls"]) == 1
    assert result["tool_calls"][0]["function"]["name"] == "read_file"


def test_parse_ignores_tool_call_with_non_dict_json(
    parser: QwenResponseParser,
) -> None:
    response = {
        "content": ('<tool_call>[]</tool_call><tool_call>{"name": "read_file", "arguments": {}}</tool_call>'),
    }

    result = parser.parse(response)

    assert len(result["tool_calls"]) == 1
    assert result["tool_calls"][0]["function"]["name"] == "read_file"


def test_parse_preserves_unicode_arguments(
    parser: QwenResponseParser,
) -> None:
    response = {
        "content": ('<tool_call>{"name": "search", "arguments": {"query": "создать сервис"}}</tool_call>'),
    }

    result = parser.parse(response)

    arguments = result["tool_calls"][0]["function"]["arguments"]

    assert "создать сервис" in arguments
    assert json.loads(arguments) == {"query": "создать сервис"}


def test_parse_generates_unique_tool_call_ids(
    parser: QwenResponseParser,
) -> None:
    response = {
        "content": ('<tool_call>{"name": "first"}</tool_call><tool_call>{"name": "second"}</tool_call>'),
    }

    result = parser.parse(response)

    ids = [call["id"] for call in result["tool_calls"]]

    assert len(ids) == 2
    assert len(set(ids)) == 2
    assert all(call_id.startswith("call_") for call_id in ids)


def test_parse_generates_tool_call_id_with_uuid(
    parser: QwenResponseParser,
) -> None:
    response = {
        "content": '<tool_call>{"name": "read_file"}</tool_call>',
    }

    with patch(
        "internal.responseparsers.qwen.uuid4",
    ) as uuid_mock:
        uuid_mock.return_value.hex = "1234567890abcdef"

        result = parser.parse(response)

    assert result["tool_calls"][0]["id"] == ("call_1234567890abcdef")


def test_parse_removes_tool_call_tags_and_strips_content(
    parser: QwenResponseParser,
) -> None:
    response = {
        "content": ('  Result\n<tool_call>{"name": "get_status"}</tool_call>\n  '),
    }

    result = parser.parse(response)

    assert result["content"] == "Result"


def test_parse_returns_none_content_when_only_tool_calls_exist(
    parser: QwenResponseParser,
) -> None:
    response = {
        "content": ('<tool_call>{"name": "first"}</tool_call><tool_call>{"name": "second"}</tool_call>'),
    }

    result = parser.parse(response)

    assert result["content"] is None
    assert len(result["tool_calls"]) == 2


def test_parse_ignores_unclosed_tool_call(
    parser: QwenResponseParser,
) -> None:
    response = {
        "content": '<tool_call>{"name": "read_file"}',
    }

    result = parser.parse(response)

    assert result is response
    assert "tool_calls" not in result
    assert result["content"] == response["content"]


def test_parse_preserves_other_response_fields(
    parser: QwenResponseParser,
) -> None:
    response = {
        "role": "assistant",
        "content": '<tool_call>{"name": "get_status"}</tool_call>',
        "finish_reason": "tool_calls",
        "usage": {"total_tokens": 100},
    }

    result = parser.parse(response)

    assert result["role"] == "assistant"
    assert result["finish_reason"] == "tool_calls"
    assert result["usage"] == {"total_tokens": 100}
    assert len(result["tool_calls"]) == 1
