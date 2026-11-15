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
        "summary": "Implementation completed",
        "files": [
            {
                "path": "src/service.py",
                "content": "class Service:\n    pass\n",
            },
        ],
    }

    assert parser.parse(response) == response


def test_parse_returns_same_response_object(
    parser: OpenAIResponseParser,
) -> None:
    response = {"status": "SUCCESS"}

    result = parser.parse(response)

    assert result is response


@pytest.mark.parametrize(
    "response",
    [
        {},
        {"content": "result"},
        {"choices": []},
        {"status": None},
        {"nested": {"items": [1, 2, 3]}},
    ],
)
def test_parse_supports_different_response_structures(
    parser: OpenAIResponseParser,
    response: dict,
) -> None:
    assert parser.parse(response) is response
