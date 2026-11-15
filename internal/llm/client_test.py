from __future__ import annotations

from typing import Any

import pytest
from openai import AsyncOpenAI

from internal.llm.client import LLMClient

BASE_URL = "http://192.168.50.236:8080/v1"
API_KEY = "none"
MODEL = "qwen3.6-35b-a3b-q6kl"

OPTS = {
    "temperature": 0.6,
    "top_p": 0.95,
    "presence_penalty": 0.0,
}


class FakeChatCompletions:
    def __init__(self, response: dict) -> None:
        self.response = response
        self.create_kwargs: dict = {}

    async def create(
        self,
        *,
        model: str,
        messages: list[dict],
        tools: list[dict] | None = None,
        **kwargs: Any,
    ) -> Any:
        self.create_kwargs = {
            "model": model,
            "messages": messages,
            "tools": tools,
            **kwargs,
        }
        return FakeResponse(self.response)


class FakeResponse:
    def __init__(self, data: dict) -> None:
        self.data = data

    def model_dump(self) -> dict:
        return self.data


@pytest.mark.asyncio
async def test_create_returns_dict_and_forwards_options() -> None:
    response = {
        "choices": [
            {
                "message": {
                    "role": "assistant",
                    "content": "Hello",
                },
            },
        ],
        "usage": {
            "prompt_tokens": 10,
            "completion_tokens": 5,
        },
    }
    completions = FakeChatCompletions(response)
    client = LLMClient(
        client=completions,
        model=MODEL,
        opts=OPTS,
    )
    messages = [{"role": "user", "content": "Hello"}]

    result = await client.create(messages=messages)

    assert result == response
    assert isinstance(result, dict)
    assert completions.create_kwargs == {
        "model": MODEL,
        "messages": messages,
        "tools": None,
        "temperature": 0.6,
        "top_p": 0.95,
        "presence_penalty": 0.0,
        "stream": False,
    }
    assert client.model == MODEL


@pytest.mark.asyncio
async def test_create_forwards_tools() -> None:
    completions = FakeChatCompletions({"choices": [], "usage": None})
    client = LLMClient(
        client=completions,
        model=MODEL,
    )
    messages = [{"role": "user", "content": "Run a tool"}]
    tools = [
        {
            "type": "function",
            "function": {
                "name": "example",
                "description": "Example tool",
                "parameters": {"type": "object", "properties": {}},
            },
        },
    ]

    result = await client.create(
        messages=messages,
        tools=tools,
    )

    assert result == {"choices": [], "usage": None}
    assert completions.create_kwargs == {
        "model": MODEL,
        "messages": messages,
        "tools": tools,
        "stream": False,
    }


@pytest.mark.asyncio
async def test_create_with_local_model() -> None:
    async with AsyncOpenAI(
        base_url=BASE_URL,
        api_key=API_KEY,
    ) as openai:
        client = LLMClient(
            client=openai.chat.completions,
            model=MODEL,
            opts=OPTS,
        )

        result = await client.create(
            messages=[
                {
                    "role": "user",
                    "content": "Reply with exactly: OK",
                },
            ],
        )

    assert isinstance(result, dict)
    assert result["choices"]
    assert result["choices"][0]["message"]["content"]
