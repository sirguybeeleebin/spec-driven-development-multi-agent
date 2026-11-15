import json

import pytest

from internal.llm.responseparsers.qwen import QwenResponseParser


def test_parse_returns_response_with_existing_tool_calls() -> None:
    parser = QwenResponseParser()
    response = {
        "content": "text",
        "tool_calls": [{"id": "call-1"}],
    }

    result = parser.parse(response)

    assert result is response
    assert result["tool_calls"] == [{"id": "call-1"}]
    assert result["content"] == "text"


def test_parse_returns_response_without_tool_calls() -> None:
    parser = QwenResponseParser()
    response = {"content": "plain response"}

    result = parser.parse(response)

    assert result is response
    assert result == {"content": "plain response"}


def test_parse_returns_response_with_empty_content() -> None:
    parser = QwenResponseParser()
    response = {"content": ""}

    result = parser.parse(response)

    assert result is response
    assert result == {"content": ""}


def test_parse_extracts_tool_call() -> None:
    parser = QwenResponseParser()
    response = {
        "content": '<tool_call>{"name": "search", "arguments": {"query": "hello"}}</tool_call>',
    }

    result = parser.parse(response)

    assert result is response
    assert result["content"] is None
    assert len(result["tool_calls"]) == 1

    tool_call = result["tool_calls"][0]

    assert tool_call["type"] == "function"
    assert tool_call["function"]["name"] == "search"
    assert json.loads(tool_call["function"]["arguments"]) == {"query": "hello"}
    assert tool_call["id"].startswith("call_")


def test_parse_extracts_tool_call_with_string_arguments() -> None:
    parser = QwenResponseParser()
    response = {
        "content": '<tool_call>{"name": "search", "arguments": "{\\"query\\": \\"hello\\"}"}</tool_call>',
    }

    result = parser.parse(response)

    assert len(result["tool_calls"]) == 1
    assert result["tool_calls"][0]["function"]["name"] == "search"
    assert json.loads(result["tool_calls"][0]["function"]["arguments"]) == {
        "query": "hello",
    }


def test_parse_extracts_multiple_tool_calls() -> None:
    parser = QwenResponseParser()
    response = {
        "content": (
            '<tool_call>{"name": "first", "arguments": {"value": 1}}</tool_call>'
            '<tool_call>{"name": "second", "arguments": {"value": 2}}</tool_call>'
        ),
    }

    result = parser.parse(response)

    assert len(result["tool_calls"]) == 2
    assert [call["function"]["name"] for call in result["tool_calls"]] == [
        "first",
        "second",
    ]
    assert [json.loads(call["function"]["arguments"]) for call in result["tool_calls"]] == [{"value": 1}, {"value": 2}]
    assert result["content"] is None


def test_parse_preserves_text_outside_tool_calls() -> None:
    parser = QwenResponseParser()
    response = {
        "content": ('before <tool_call>{"name": "search", "arguments": {}}</tool_call> after'),
    }

    result = parser.parse(response)

    assert result["content"] == "before  after"
    assert len(result["tool_calls"]) == 1


def test_parse_returns_response_when_tool_call_json_is_invalid() -> None:
    parser = QwenResponseParser()
    response = {"content": "<tool_call>{invalid json}</tool_call>"}

    result = parser.parse(response)

    assert result is response
    assert result == {"content": "<tool_call>{invalid json}</tool_call>"}


@pytest.mark.parametrize(
    "tool_call",
    [
        [],
        "not a dictionary",
        {"arguments": {}},
        {"name": 123, "arguments": {}},
        {"name": "search", "arguments": []},
        {"name": "search", "arguments": "invalid json"},
        {"name": "search", "arguments": "[1, 2, 3]"},
    ],
)
def test_parse_skips_invalid_tool_call_data(tool_call: object) -> None:
    parser = QwenResponseParser()
    response = {
        "content": f"<tool_call>{json.dumps(tool_call)}</tool_call>",
    }

    result = parser.parse(response)

    assert result is response
    assert "tool_calls" not in result


def test_parse_skips_invalid_tool_call_and_extracts_valid_one() -> None:
    parser = QwenResponseParser()
    response = {
        "content": (
            "<tool_call>{invalid json}</tool_call>"
            '<tool_call>{"name": "search", "arguments": {"query": "hello"}}</tool_call>'
        ),
    }

    result = parser.parse(response)

    assert len(result["tool_calls"]) == 1
    assert result["tool_calls"][0]["function"]["name"] == "search"
    assert json.loads(result["tool_calls"][0]["function"]["arguments"]) == {
        "query": "hello",
    }


def test_parse_generates_unique_tool_call_ids() -> None:
    parser = QwenResponseParser()
    response = {
        "content": (
            '<tool_call>{"name": "first", "arguments": {}}</tool_call>'
            '<tool_call>{"name": "second", "arguments": {}}</tool_call>'
        ),
    }

    result = parser.parse(response)

    call_ids = [call["id"] for call in result["tool_calls"]]

    assert len(call_ids) == 2
    assert len(set(call_ids)) == 2


def test_parse_serializes_unicode_arguments_without_ascii_escaping() -> None:
    parser = QwenResponseParser()
    response = {
        "content": '<tool_call>{"name": "search", "arguments": {"query": "привет"}}</tool_call>',
    }

    result = parser.parse(response)

    arguments = result["tool_calls"][0]["function"]["arguments"]

    assert "привет" in arguments
    assert json.loads(arguments) == {"query": "привет"}


def test_parse_removes_tool_call_tags_and_strips_content() -> None:
    parser = QwenResponseParser()
    response = {
        "content": ('  explanation  <tool_call>{"name": "search", "arguments": {}}</tool_call>  '),
    }

    result = parser.parse(response)

    assert result["content"] == "explanation"
    assert len(result["tool_calls"]) == 1


def test_parse_returns_none_content_when_only_tool_call_is_present() -> None:
    parser = QwenResponseParser()
    response = {
        "content": ' \n<tool_call>{"name": "search", "arguments": {}}</tool_call>\n ',
    }

    result = parser.parse(response)

    assert result["content"] is None
    assert len(result["tool_calls"]) == 1
