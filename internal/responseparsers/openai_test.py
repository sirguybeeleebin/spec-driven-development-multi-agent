from __future__ import annotations

import pytest

from internal.responseparsers.openai import OpenAIResponseParser


@pytest.fixture
def parser() -> OpenAIResponseParser:
    return OpenAIResponseParser()


def test_parse_returns_response_unchanged(
    parser: OpenAIResponseParser,
) -> None:
    response = {
        "id": "response-123",
        "choices": [
            {
                "message": {
                    "role": "assistant",
                    "content": '{"summary": "Completed"}',
                },
            },
        ],
    }

    result = parser.parse(response)

    assert result == response


def test_parse_returns_same_response_object(
    parser: OpenAIResponseParser,
) -> None:
    response = {"content": "result"}

    result = parser.parse(response)

    assert result is response


@pytest.mark.parametrize(
    "response",
    [
        {},
        {"content": "result"},
        {"choices": []},
        {"usage": {"total_tokens": 10}},
        {"content": None},
        {"content": ""},
    ],
)
def test_parse_returns_different_response_shapes_unchanged(
    parser: OpenAIResponseParser,
    response: dict,
) -> None:
    assert parser.parse(response) is response


def test_parse_preserves_nested_response_data(
    parser: OpenAIResponseParser,
) -> None:
    response = {
        "choices": [
            {
                "message": {
                    "role": "assistant",
                    "content": "result",
                    "tool_calls": [
                        {
                            "id": "call-1",
                            "function": {
                                "name": "read_file",
                                "arguments": '{"path": "main.py"}',
                            },
                        },
                    ],
                },
            },
        ],
        "usage": {
            "prompt_tokens": 10,
            "completion_tokens": 20,
            "total_tokens": 30,
        },
    }

    result = parser.parse(response)

    assert result is response
    assert result["choices"] == response["choices"]
    assert result["usage"] == response["usage"]
