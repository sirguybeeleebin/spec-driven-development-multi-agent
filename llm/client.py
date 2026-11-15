from __future__ import annotations

from typing import Any, Protocol


class ChatCompletions(Protocol):
    async def create(
        self,
        *,
        model: str,
        messages: list[dict],
        tools: list[dict] | None = None,
        **kwargs: Any,
    ) -> Any: ...


class LLMClient:
    def __init__(
        self,
        *,
        client: ChatCompletions,
        model: str,
        opts: dict | None = None,
    ) -> None:
        self._client = client
        self._model = model
        self._opts = opts or {}

    @property
    def model(self) -> str:
        return self._model

    async def create(
        self,
        *,
        messages: list[dict],
        tools: list[dict] | None = None,
    ) -> dict:
        response = await self._client.create(
            model=self._model,
            messages=messages,
            tools=tools,
            **{
                **self._opts,
                "stream": False,
            },
        )

        return response.model_dump()
