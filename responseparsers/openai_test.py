from responseparsers.openai import OpenAIResponseParser


def test_parse_returns_response_unchanged() -> None:
    response = {
        "id": "response-1",
        "model": "gpt-4",
        "choices": [
            {
                "message": {
                    "role": "assistant",
                    "content": "Hello",
                },
            },
        ],
    }

    parser = OpenAIResponseParser()

    assert parser.parse(response) == response


def test_parse_returns_same_response_object() -> None:
    response = {"content": "Hello"}

    parser = OpenAIResponseParser()

    result = parser.parse(response)

    assert result is response


def test_parse_returns_empty_dict() -> None:
    response = {}

    parser = OpenAIResponseParser()

    assert parser.parse(response) == {}


def test_parse_preserves_nested_data() -> None:
    response = {
        "choices": [
            {
                "message": {
                    "tool_calls": [
                        {
                            "id": "call-1",
                            "function": {
                                "name": "read_file",
                                "arguments": '{"path": "README.md"}',
                            },
                        },
                    ],
                },
            },
        ],
    }

    parser = OpenAIResponseParser()

    result = parser.parse(response)

    assert result is response
    assert result["choices"][0]["message"]["tool_calls"][0]["function"] == {
        "name": "read_file",
        "arguments": '{"path": "README.md"}',
    }
