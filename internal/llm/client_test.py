from types import SimpleNamespace
from unittest.mock import Mock, call, patch

import pytest

from internal.llm.client import LLMClient
from internal.models import MetricName, Role


@pytest.fixture
def openai_client():
    return Mock()


@pytest.fixture
def response_parser():
    parser = Mock()
    parser.parse.side_effect = lambda response: response
    return parser


@pytest.fixture
def llm_client(openai_client, response_parser):
    return LLMClient(
        client=openai_client,
        model="test-model",
        opts={"temperature": 0.6, "top_p": 0.95},
        response_parsers=[response_parser],
    )


def make_chunk(
    *,
    role=None,
    content=None,
    refusal=None,
    tool_calls=None,
    usage=None,
    choices=True,
):
    delta = SimpleNamespace(
        role=role,
        content=content,
        refusal=refusal,
        tool_calls=tool_calls,
    )

    return SimpleNamespace(
        choices=[SimpleNamespace(delta=delta)] if choices else [],
        usage=usage,
    )


def make_tool_call(
    *,
    index,
    call_id=None,
    call_type=None,
    name=None,
    arguments=None,
):
    function = None

    if name is not None or arguments is not None:
        function = SimpleNamespace(name=name, arguments=arguments)

    return SimpleNamespace(
        index=index,
        id=call_id,
        type=call_type,
        function=function,
    )


def test_complete_sends_request_with_expected_arguments(
    llm_client,
    openai_client,
):
    openai_client.chat.completions.create.return_value = []

    messages = [{"role": "user", "content": "Hello"}]
    tools = [{"type": "function", "function": {"name": "test"}}]

    llm_client.complete(messages, tools)

    openai_client.chat.completions.create.assert_called_once_with(
        model="test-model",
        messages=messages,
        tools=tools,
        parallel_tool_calls=True,
        stream=True,
        stream_options={"include_usage": True},
        temperature=0.6,
        top_p=0.95,
    )


def test_complete_sends_none_when_tools_are_not_provided(
    llm_client,
    openai_client,
):
    openai_client.chat.completions.create.return_value = []

    llm_client.complete([{"role": "user", "content": "Hello"}])

    openai_client.chat.completions.create.assert_called_once()
    kwargs = openai_client.chat.completions.create.call_args.kwargs

    assert kwargs["tools"] is None
    assert "tool_choice" not in kwargs


def test_complete_passes_tool_choice_from_opts(
    openai_client,
):
    llm_client = LLMClient(
        client=openai_client,
        model="test-model",
        opts={"tool_choice": "required"},
        response_parsers=[],
    )
    openai_client.chat.completions.create.return_value = []

    llm_client.complete(
        [{"role": "user", "content": "Hello"}],
        tools=[{"type": "function", "function": {"name": "test"}}],
    )

    kwargs = openai_client.chat.completions.create.call_args.kwargs

    assert kwargs["tool_choice"] == "required"


def test_complete_collects_content_from_multiple_chunks(
    llm_client,
    openai_client,
    response_parser,
):
    openai_client.chat.completions.create.return_value = [
        make_chunk(content="Hello "),
        make_chunk(content="world"),
    ]

    with patch("builtins.print") as print_mock:
        result, _ = llm_client.complete([{"role": "user", "content": "Hi"}])

    assert result == {
        "role": Role.ASSISTANT,
        "content": "Hello world",
    }

    assert print_mock.call_args_list == [
        call("Hello ", end="", flush=True),
        call("world", end="", flush=True),
        call(flush=True),
    ]

    response_parser.parse.assert_called_once_with(result)


def test_complete_collects_refusal(
    llm_client,
    openai_client,
):
    openai_client.chat.completions.create.return_value = [make_chunk(refusal="I cannot help with that request.")]

    with patch("builtins.print"):
        result, _ = llm_client.complete([{"role": "user", "content": "Request"}])

    assert result["content"] == "I cannot help with that request."


def test_complete_uses_role_from_stream(
    llm_client,
    openai_client,
):
    openai_client.chat.completions.create.return_value = [make_chunk(role="assistant", content="Hello")]

    with patch("builtins.print"):
        result, _ = llm_client.complete([{"role": "user", "content": "Hi"}])

    assert result["role"] == Role.ASSISTANT


def test_complete_collects_tool_call(
    llm_client,
    openai_client,
):
    openai_client.chat.completions.create.return_value = [
        make_chunk(
            tool_calls=[
                make_tool_call(
                    index=0,
                    call_id="call-1",
                    call_type="function",
                    name="get_weather",
                    arguments='{"city":',
                )
            ]
        ),
        make_chunk(
            tool_calls=[
                make_tool_call(
                    index=0,
                    arguments='"London"}',
                )
            ]
        ),
    ]

    with patch("builtins.print"):
        result, _ = llm_client.complete(
            [{"role": "user", "content": "Weather"}],
            tools=[{"type": "function"}],
        )

    assert result["tool_calls"] == [
        {
            "id": "call-1",
            "type": "function",
            "function": {
                "name": "get_weather",
                "arguments": '{"city":"London"}',
            },
        }
    ]


def test_complete_collects_multiple_tool_calls_in_index_order(
    llm_client,
    openai_client,
):
    openai_client.chat.completions.create.return_value = [
        make_chunk(
            tool_calls=[
                make_tool_call(
                    index=1,
                    call_id="call-2",
                    name="second",
                    arguments="{}",
                ),
                make_tool_call(
                    index=0,
                    call_id="call-1",
                    name="first",
                    arguments="{}",
                ),
            ]
        )
    ]

    with patch("builtins.print"):
        result, _ = llm_client.complete(
            [{"role": "user", "content": "Run tools"}],
            tools=[{"type": "function"}],
        )

    assert [tool_call["id"] for tool_call in result["tool_calls"]] == [
        "call-1",
        "call-2",
    ]

    assert [tool_call["function"]["name"] for tool_call in result["tool_calls"]] == ["first", "second"]


def test_complete_collects_usage(
    llm_client,
    openai_client,
):
    usage = SimpleNamespace(
        prompt_tokens=10,
        completion_tokens=20,
    )

    openai_client.chat.completions.create.return_value = [
        make_chunk(content="Hello"),
        make_chunk(usage=usage, choices=False),
    ]

    with patch("internal.llm.client.perf_counter", side_effect=[1.0, 2.5]):
        with patch("builtins.print"):
            _, metrics = llm_client.complete([{"role": "user", "content": "Hi"}])

    assert metrics == {
        MetricName.DURATION_SEC: 1.5,
        MetricName.REQUEST_TOKENS: 10,
        MetricName.RESPONSE_TOKENS: 20,
    }


def test_complete_returns_zero_tokens_when_usage_is_missing(
    llm_client,
    openai_client,
):
    openai_client.chat.completions.create.return_value = [make_chunk(content="Hello")]

    with patch("internal.llm.client.perf_counter", side_effect=[1.0, 2.0]):
        with patch("builtins.print"):
            _, metrics = llm_client.complete([{"role": "user", "content": "Hi"}])

    assert metrics == {
        MetricName.DURATION_SEC: 1.0,
        MetricName.REQUEST_TOKENS: 0,
        MetricName.RESPONSE_TOKENS: 0,
    }


def test_complete_uses_latest_usage(
    llm_client,
    openai_client,
):
    first_usage = SimpleNamespace(
        prompt_tokens=10,
        completion_tokens=20,
    )
    last_usage = SimpleNamespace(
        prompt_tokens=30,
        completion_tokens=40,
    )

    openai_client.chat.completions.create.return_value = [
        make_chunk(usage=first_usage, choices=False),
        make_chunk(usage=last_usage, choices=False),
    ]

    with patch("builtins.print"):
        _, metrics = llm_client.complete([{"role": "user", "content": "Hi"}])

    assert metrics[MetricName.REQUEST_TOKENS] == 30
    assert metrics[MetricName.RESPONSE_TOKENS] == 40


def test_complete_skips_chunks_without_choices(
    llm_client,
    openai_client,
):
    openai_client.chat.completions.create.return_value = [
        make_chunk(content="ignored", choices=False),
        make_chunk(content="Hello"),
    ]

    with patch("builtins.print"):
        result, _ = llm_client.complete([{"role": "user", "content": "Hi"}])

    assert result["content"] == "Hello"


def test_complete_returns_empty_assistant_message_for_empty_stream(
    llm_client,
    openai_client,
):
    openai_client.chat.completions.create.return_value = []

    with patch("builtins.print") as print_mock:
        result, metrics = llm_client.complete([{"role": "user", "content": "Hi"}])

    assert result == {
        "role": Role.ASSISTANT,
        "content": "",
    }
    assert metrics[MetricName.REQUEST_TOKENS] == 0
    assert metrics[MetricName.RESPONSE_TOKENS] == 0
    print_mock.assert_not_called()


def test_complete_applies_response_parsers_in_order(
    openai_client,
):
    first_parser = Mock()
    second_parser = Mock()

    first_parser.parse.return_value = {
        "role": Role.ASSISTANT,
        "content": "first",
    }
    second_parser.parse.return_value = {
        "role": Role.ASSISTANT,
        "content": "second",
    }

    llm_client = LLMClient(
        client=openai_client,
        model="test-model",
        opts={},
        response_parsers=[first_parser, second_parser],
    )

    openai_client.chat.completions.create.return_value = [make_chunk(content="original")]

    with patch("builtins.print"):
        result, _ = llm_client.complete([{"role": "user", "content": "Hi"}])

    assert result == {
        "role": Role.ASSISTANT,
        "content": "second",
    }

    first_parser.parse.assert_called_once_with(
        {
            "role": Role.ASSISTANT,
            "content": "original",
        }
    )
    second_parser.parse.assert_called_once_with(
        {
            "role": Role.ASSISTANT,
            "content": "first",
        }
    )


def test_complete_does_not_call_parsers_when_none_are_configured(
    openai_client,
):
    llm_client = LLMClient(
        client=openai_client,
        model="test-model",
        opts={},
        response_parsers=[],
    )

    openai_client.chat.completions.create.return_value = [make_chunk(content="Hello")]

    with patch("builtins.print"):
        result, _ = llm_client.complete([{"role": "user", "content": "Hi"}])

    assert result == {
        "role": Role.ASSISTANT,
        "content": "Hello",
    }


def test_complete_propagates_api_error(
    llm_client,
    openai_client,
):
    error = RuntimeError("API error")
    openai_client.chat.completions.create.side_effect = error

    with pytest.raises(RuntimeError) as exc_info:
        llm_client.complete([{"role": "user", "content": "Hi"}])

    assert exc_info.value is error


def test_complete_propagates_parser_error(
    llm_client,
    openai_client,
    response_parser,
):
    error = ValueError("Parser error")
    response_parser.parse.side_effect = error

    openai_client.chat.completions.create.return_value = [make_chunk(content="Hello")]

    with patch("builtins.print"):
        with pytest.raises(ValueError) as exc_info:
            llm_client.complete([{"role": "user", "content": "Hi"}])

    assert exc_info.value is error
