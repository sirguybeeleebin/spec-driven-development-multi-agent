from __future__ import annotations

from time import perf_counter
from typing import Protocol

from openai import OpenAI

from internal.models import MetricName, Role


class ResponseParser(Protocol):
    def parse(self, response: dict) -> dict: ...


class LLMClient:
    def __init__(
        self,
        *,
        client: OpenAI,
        model: str,
        opts: dict,
        response_parsers: list[ResponseParser],
    ) -> None:
        self._client = client
        self._model = model
        self._opts = opts
        self._response_parsers = response_parsers

    def complete(
        self,
        messages: list[dict],
        tools: list[dict] | None = None,
    ) -> tuple[dict, dict]:
        started_at = perf_counter()

        response = self._client.chat.completions.create(
            model=self._model,
            messages=messages,
            tools=tools or None,
            parallel_tool_calls=True,
            stream=True,
            stream_options={"include_usage": True},
            **self._opts,
        )

        content = ""
        tool_calls: dict[int, dict] = {}
        usage = None
        role = Role.ASSISTANT

        for chunk in response:
            if chunk.usage:
                usage = chunk.usage

            if not chunk.choices:
                continue

            delta = chunk.choices[0].delta

            if delta.role:
                role = Role(delta.role)

            if delta.content:
                content += delta.content
                print(delta.content, end="", flush=True)

            if delta.refusal:
                content += delta.refusal
                print(delta.refusal, end="", flush=True)

            if delta.tool_calls:
                for tool_call_delta in delta.tool_calls:
                    index = tool_call_delta.index

                    if index not in tool_calls:
                        tool_calls[index] = {
                            "id": "",
                            "type": "function",
                            "function": {
                                "name": "",
                                "arguments": "",
                            },
                        }

                    tool_call = tool_calls[index]

                    if tool_call_delta.id:
                        tool_call["id"] = tool_call_delta.id

                    if tool_call_delta.type:
                        tool_call["type"] = tool_call_delta.type

                    if tool_call_delta.function:
                        if tool_call_delta.function.name:
                            name = tool_call_delta.function.name
                            tool_call["function"]["name"] += name
                            print(name, end="", flush=True)

                        if tool_call_delta.function.arguments:
                            arguments = tool_call_delta.function.arguments
                            tool_call["function"]["arguments"] += arguments
                            print(arguments, end="", flush=True)

        if content or tool_calls:
            print(flush=True)

        assistant_message = {
            "role": role,
            "content": content,
        }

        if tool_calls:
            assistant_message["tool_calls"] = [tool_calls[index] for index in sorted(tool_calls)]

        metrics = {
            MetricName.DURATION_SEC: perf_counter() - started_at,
            MetricName.REQUEST_TOKENS: usage.prompt_tokens if usage else 0,
            MetricName.RESPONSE_TOKENS: usage.completion_tokens if usage else 0,
        }

        for parser in self._response_parsers:
            assistant_message = parser.parse(assistant_message)

        return assistant_message, metrics
