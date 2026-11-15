from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest

from internal.llm.client import LLMClient

MODEL = "qwen3.6-35b-a3b-q6kl"

OPTS = {
    "temperature": 0.6,
    "top_p": 0.95,
    "presence_penalty": 0.0,
}


@pytest.fixture
def chat_completions() -> MagicMock:
    client = MagicMock()
    client.create = AsyncMock()
    return client


@pytest.fixture
def response() -> MagicMock:
    result = MagicMock()
    result.model_dump.return_value = {
        "choices": [
            {
                "message": {
                    "role": "assistant",
                    "content": "Implementation plan",
                },
            },
        ],
    }
    return result


@pytest.fixture
def llm_client(chat_completions: MagicMock) -> LLMClient:
    return LLMClient(
        client=chat_completions,
        model=MODEL,
        opts=OPTS,
    )


def test_llm_client_stores_model(
    llm_client: LLMClient,
) -> None:
    assert llm_client.model == MODEL


def test_llm_client_uses_empty_options_by_default(
    chat_completions: MagicMock,
) -> None:
    client = LLMClient(
        client=chat_completions,
        model=MODEL,
    )

    assert client._opts == {}


def test_llm_client_preserves_provider_options(
    chat_completions: MagicMock,
) -> None:
    opts = {
        "temperature": 0.6,
        "top_p": 0.95,
        "presence_penalty": 0.0,
    }

    client = LLMClient(
        client=chat_completions,
        model=MODEL,
        opts=opts,
    )

    assert client._opts == opts


def test_llm_client_uses_empty_options_for_empty_dict(
    chat_completions: MagicMock,
) -> None:
    client = LLMClient(
        client=chat_completions,
        model=MODEL,
        opts={},
    )

    assert client._opts == {}


@pytest.mark.asyncio
async def test_create_passes_model_to_provider(
    llm_client: LLMClient,
    chat_completions: MagicMock,
    response: MagicMock,
) -> None:
    chat_completions.create.return_value = response

    await llm_client.create(messages=[])

    chat_completions.create.assert_awaited_once_with(
        model=MODEL,
        messages=[],
        tools=None,
        temperature=0.6,
        top_p=0.95,
        presence_penalty=0.0,
        stream=False,
    )


@pytest.mark.asyncio
async def test_create_passes_messages_to_provider(
    llm_client: LLMClient,
    chat_completions: MagicMock,
    response: MagicMock,
) -> None:
    chat_completions.create.return_value = response
    messages = [
        {"role": "system", "content": "You are a researcher."},
        {"role": "user", "content": "Analyze the project."},
    ]

    await llm_client.create(messages=messages)

    chat_completions.create.assert_awaited_once_with(
        model=MODEL,
        messages=messages,
        tools=None,
        temperature=0.6,
        top_p=0.95,
        presence_penalty=0.0,
        stream=False,
    )


@pytest.mark.asyncio
async def test_create_passes_tools_to_provider(
    llm_client: LLMClient,
    chat_completions: MagicMock,
    response: MagicMock,
) -> None:
    chat_completions.create.return_value = response
    tools = [
        {
            "type": "function",
            "function": {
                "name": "read",
                "description": "Read a file.",
            },
        },
    ]

    await llm_client.create(
        messages=[],
        tools=tools,
    )

    chat_completions.create.assert_awaited_once_with(
        model=MODEL,
        messages=[],
        tools=tools,
        temperature=0.6,
        top_p=0.95,
        presence_penalty=0.0,
        stream=False,
    )


@pytest.mark.asyncio
async def test_create_passes_none_tools_by_default(
    llm_client: LLMClient,
    chat_completions: MagicMock,
    response: MagicMock,
) -> None:
    chat_completions.create.return_value = response

    await llm_client.create(messages=[])

    assert chat_completions.create.await_args.kwargs["tools"] is None


@pytest.mark.asyncio
async def test_create_forces_stream_false(
    chat_completions: MagicMock,
    response: MagicMock,
) -> None:
    chat_completions.create.return_value = response
    client = LLMClient(
        client=chat_completions,
        model=MODEL,
        opts={"stream": True},
    )

    await client.create(messages=[])

    assert chat_completions.create.await_args.kwargs["stream"] is False


@pytest.mark.asyncio
async def test_create_returns_model_dump(
    llm_client: LLMClient,
    chat_completions: MagicMock,
    response: MagicMock,
) -> None:
    expected = {
        "choices": [
            {
                "message": {
                    "role": "assistant",
                    "content": "Implementation plan",
                },
            },
        ],
    }
    response.model_dump.return_value = expected
    chat_completions.create.return_value = response

    result = await llm_client.create(messages=[])

    assert result == expected
    response.model_dump.assert_called_once_with()


@pytest.mark.asyncio
async def test_create_calls_model_dump_once(
    llm_client: LLMClient,
    chat_completions: MagicMock,
    response: MagicMock,
) -> None:
    chat_completions.create.return_value = response

    await llm_client.create(messages=[])

    response.model_dump.assert_called_once_with()


@pytest.mark.asyncio
async def test_create_propagates_provider_error(
    llm_client: LLMClient,
    chat_completions: MagicMock,
) -> None:
    chat_completions.create.side_effect = RuntimeError("Provider error")

    with pytest.raises(RuntimeError, match="Provider error"):
        await llm_client.create(messages=[])


@pytest.mark.asyncio
async def test_create_propagates_model_dump_error(
    llm_client: LLMClient,
    chat_completions: MagicMock,
    response: MagicMock,
) -> None:
    response.model_dump.side_effect = ValueError("Invalid response")
    chat_completions.create.return_value = response

    with pytest.raises(ValueError, match="Invalid response"):
        await llm_client.create(messages=[])


@pytest.mark.asyncio
async def test_create_does_not_modify_provider_options(
    chat_completions: MagicMock,
    response: MagicMock,
) -> None:
    chat_completions.create.return_value = response
    opts = {
        "temperature": 0.6,
        "top_p": 0.95,
        "presence_penalty": 0.0,
    }
    original_opts = opts.copy()

    client = LLMClient(
        client=chat_completions,
        model=MODEL,
        opts=opts,
    )

    await client.create(messages=[])

    assert opts == original_opts


@pytest.mark.asyncio
async def test_create_does_not_modify_messages_or_tools(
    llm_client: LLMClient,
    chat_completions: MagicMock,
    response: MagicMock,
) -> None:
    chat_completions.create.return_value = response
    messages = [{"role": "user", "content": "Implement repository."}]
    tools = [{"type": "function", "function": {"name": "read"}}]

    original_messages = [message.copy() for message in messages]
    original_tools = [{"type": tool["type"], "function": tool["function"].copy()} for tool in tools]

    await llm_client.create(
        messages=messages,
        tools=tools,
    )

    assert messages == original_messages
    assert tools == original_tools
