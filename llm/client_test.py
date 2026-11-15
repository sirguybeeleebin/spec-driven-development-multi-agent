from __future__ import annotations

from typing import Any

import pytest

from llm.client import LLMClient


class StubResponse:
    def __init__(self, data: dict) -> None:
        self.data = data

    def model_dump(self) -> dict:
        return self.data


class StubChatCompletions:
    def __init__(
        self,
        response: Any = None,
    ) -> None:
        self.response = response or StubResponse({"choices": []})
        self.received_kwargs: dict | None = None

    async def create(
        self,
        *,
        model: str,
        messages: list[dict],
        tools: list[dict] | None = None,
        **kwargs: Any,
    ) -> Any:
        self.received_kwargs = {
            "model": model,
            "messages": messages,
            "tools": tools,
            **kwargs,
        }
        return self.response


def test_init_stores_model() -> None:
    client = StubChatCompletions()

    llm = LLMClient(
        client=client,
        model="test-model",
    )

    assert llm.model == "test-model"


def test_init_uses_empty_opts_by_default() -> None:
    client = StubChatCompletions()

    llm = LLMClient(
        client=client,
        model="test-model",
    )

    assert llm._opts == {}


def test_init_stores_opts() -> None:
    client = StubChatCompletions()
    opts = {
        "temperature": 0.2,
        "max_tokens": 100,
    }

    llm = LLMClient(
        client=client,
        model="test-model",
        opts=opts,
    )

    assert llm._opts == opts


@pytest.mark.asyncio
async def test_create_passes_model_messages_and_tools() -> None:
    client = StubChatCompletions()

    llm = LLMClient(
        client=client,
        model="test-model",
    )

    messages = [
        {"role": "user", "content": "Hello"},
    ]
    tools = [
        {"type": "function", "function": {"name": "test"}},
    ]

    await llm.create(
        messages=messages,
        tools=tools,
    )

    assert client.received_kwargs == {
        "model": "test-model",
        "messages": messages,
        "tools": tools,
        "stream": False,
    }


@pytest.mark.asyncio
async def test_create_passes_none_tools() -> None:
    client = StubChatCompletions()

    llm = LLMClient(
        client=client,
        model="test-model",
    )

    messages = [
        {"role": "user", "content": "Hello"},
    ]

    await llm.create(messages=messages)

    assert client.received_kwargs == {
        "model": "test-model",
        "messages": messages,
        "tools": None,
        "stream": False,
    }


@pytest.mark.asyncio
async def test_create_passes_opts() -> None:
    client = StubChatCompletions()
    opts = {
        "temperature": 0.2,
        "max_tokens": 100,
        "top_p": 0.9,
    }

    llm = LLMClient(
        client=client,
        model="test-model",
        opts=opts,
    )

    await llm.create(
        messages=[{"role": "user", "content": "Hello"}],
    )

    assert client.received_kwargs == {
        "model": "test-model",
        "messages": [{"role": "user", "content": "Hello"}],
        "tools": None,
        "temperature": 0.2,
        "max_tokens": 100,
        "top_p": 0.9,
        "stream": False,
    }


@pytest.mark.asyncio
async def test_create_forces_stream_false() -> None:
    client = StubChatCompletions()

    llm = LLMClient(
        client=client,
        model="test-model",
        opts={"stream": True},
    )

    await llm.create(
        messages=[{"role": "user", "content": "Hello"}],
    )

    assert client.received_kwargs["stream"] is False


@pytest.mark.asyncio
async def test_create_returns_model_dump() -> None:
    response_data = {
        "id": "response-1",
        "choices": [
            {
                "message": {
                    "role": "assistant",
                    "content": "Hello",
                },
            },
        ],
    }
    client = StubChatCompletions(
        response=StubResponse(response_data),
    )

    llm = LLMClient(
        client=client,
        model="test-model",
    )

    result = await llm.create(
        messages=[{"role": "user", "content": "Hi"}],
    )

    assert result == response_data


@pytest.mark.asyncio
async def test_create_propagates_client_exception() -> None:
    class FailingChatCompletions:
        async def create(self, **kwargs: Any) -> Any:
            raise RuntimeError("API request failed")

    llm = LLMClient(
        client=FailingChatCompletions(),
        model="test-model",
    )

    with pytest.raises(RuntimeError, match="API request failed"):
        await llm.create(
            messages=[{"role": "user", "content": "Hello"}],
        )


@pytest.mark.asyncio
async def test_create_propagates_model_dump_exception() -> None:
    class InvalidResponse:
        def model_dump(self) -> dict:
            raise ValueError("Invalid response")

    client = StubChatCompletions(response=InvalidResponse())

    llm = LLMClient(
        client=client,
        model="test-model",
    )

    with pytest.raises(ValueError, match="Invalid response"):
        await llm.create(
            messages=[{"role": "user", "content": "Hello"}],
        )
