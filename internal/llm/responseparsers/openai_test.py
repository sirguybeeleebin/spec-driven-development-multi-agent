from internal.llm.responseparsers.openai import OpenAIResponseParser


def test_parse_returns_response() -> None:
    parser = OpenAIResponseParser()
    response = {"id": "response-1", "choices": [{"message": {"content": "Hello"}}]}

    result = parser.parse(response)

    assert result == response


def test_parse_returns_same_response_object() -> None:
    parser = OpenAIResponseParser()
    response = {"id": "response-1"}

    result = parser.parse(response)

    assert result is response


def test_parse_returns_empty_response() -> None:
    parser = OpenAIResponseParser()
    response = {}

    result = parser.parse(response)

    assert result == response


def test_parse_preserves_nested_response_data() -> None:
    parser = OpenAIResponseParser()
    response = {
        "id": "response-1",
        "choices": [
            {
                "message": {
                    "role": "assistant",
                    "content": "Hello",
                    "tool_calls": [{"id": "call-1", "function": {"name": "test"}}],
                },
            },
        ],
        "usage": {"total_tokens": 10},
    }

    result = parser.parse(response)

    assert result == response
    assert result["choices"][0]["message"]["tool_calls"] == response["choices"][0]["message"]["tool_calls"]
    assert result["usage"] == response["usage"]
