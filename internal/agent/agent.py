from __future__ import annotations

import asyncio
import json
from datetime import UTC, datetime
from time import perf_counter
from typing import Protocol
from uuid import uuid4

from internal.models import MetricNames, Roles


class Queue(Protocol):
    async def put(self, item: dict) -> None: ...


class LLMClient(Protocol):
    @property
    def model(self) -> str: ...

    async def create(
        self,
        *,
        messages: list[dict],
        tools: list[dict] | None = None,
    ) -> dict: ...


class PromptProvider(Protocol):
    @property
    def system(self) -> str: ...

    @property
    def final_user(self) -> str: ...

    def format_user(self, context: dict, skills: list[dict]) -> str: ...

    def parse_final_response(self, response: str) -> dict: ...


class ResponseParser(Protocol):
    def parse(self, response: dict) -> dict: ...


class Tool(Protocol):
    @property
    def name(self) -> str: ...

    def get_openai_schema(self) -> dict: ...

    async def execute(self, args: dict) -> dict: ...


class Guardrail(Protocol):
    def check(self, tool_call: dict) -> None: ...


class SkillRepository(Protocol):
    async def list(self) -> list[dict]: ...


class Agent:
    def __init__(
        self,
        *,
        llm_client: LLMClient,
        queue: Queue,
        prompt_provider: PromptProvider,
        skill_repository: SkillRepository,
        tools: list[Tool],
        guardrails: list[Guardrail],
        response_parsers: list[ResponseParser],
        num_iterations: int,
    ) -> None:
        self._llm_client = llm_client
        self._queue = queue
        self._prompt_provider = prompt_provider
        self._skill_repository = skill_repository
        self._tools = tools
        self._tools_by_name = {tool.name: tool for tool in tools}
        self._guardrails = guardrails
        self._response_parsers = response_parsers
        self._num_iterations = num_iterations

    async def run(self, context: dict) -> dict:
        started_at = perf_counter()
        trace_id = str(uuid4())
        sequence = 0
        metrics = []

        sequence += 1
        await self._queue.put(
            {
                "type": "log",
                "data": {
                    "level": "info",
                    "source": "agent",
                    "event": "started",
                    "message": "Agent started",
                    "timestamp": datetime.now(UTC).isoformat(),
                    "trace_id": trace_id,
                    "sequence": sequence,
                    "elapsed_sec": 0,
                    "details": {
                        "model": self._llm_client.model,
                    },
                },
            },
        )

        skills = await self._skill_repository.list()

        messages = [
            {
                "role": Roles.SYSTEM,
                "content": self._prompt_provider.system,
            },
            {
                "role": Roles.USER,
                "content": self._prompt_provider.format_user(
                    context,
                    skills,
                ),
            },
        ]

        tool_schemas = [tool.get_openai_schema() for tool in self._tools]

        for iteration in range(1, self._num_iterations + 1):
            request_started_at = perf_counter()

            try:
                completion = await self._llm_client.create(
                    messages=messages.copy(),
                    tools=tool_schemas or None,
                )
            except asyncio.CancelledError:
                raise
            except Exception as error:
                sequence += 1
                await self._queue.put(
                    {
                        "type": "log",
                        "data": {
                            "level": "error",
                            "source": "llm",
                            "event": "request_failed",
                            "message": "LLM request failed",
                            "timestamp": datetime.now(UTC).isoformat(),
                            "trace_id": trace_id,
                            "sequence": sequence,
                            "elapsed_sec": round(
                                perf_counter() - started_at,
                                3,
                            ),
                            "details": {
                                "iteration": iteration,
                                "error_type": type(error).__name__,
                                "error": str(error),
                            },
                        },
                    },
                )
                raise

            response = completion["choices"][0]["message"]
            response["role"] = Roles(response["role"])
            response["content"] = response.get("content") or ""

            try:
                for parser in self._response_parsers:
                    response = parser.parse(response)
            except Exception as error:
                sequence += 1
                await self._queue.put(
                    {
                        "type": "log",
                        "data": {
                            "level": "error",
                            "source": "agent",
                            "event": "response_parsing_failed",
                            "message": "Response parsing failed",
                            "timestamp": datetime.now(UTC).isoformat(),
                            "trace_id": trace_id,
                            "sequence": sequence,
                            "elapsed_sec": round(
                                perf_counter() - started_at,
                                3,
                            ),
                            "details": {
                                "iteration": iteration,
                                "error_type": type(error).__name__,
                                "error": str(error),
                            },
                        },
                    },
                )
                raise

            messages.append(response)

            usage = completion.get("usage") or {}
            metrics.append(
                {
                    MetricNames.DURATION_SEC: (perf_counter() - request_started_at),
                    MetricNames.REQUEST_TOKENS: usage.get(
                        "prompt_tokens",
                        0,
                    ),
                    MetricNames.RESPONSE_TOKENS: usage.get(
                        "completion_tokens",
                        0,
                    ),
                },
            )

            tool_calls = response.get("tool_calls", [])

            for tool_call in tool_calls:
                name = tool_call["function"]["name"]
                arguments = tool_call["function"]["arguments"]
                tool_call_id = tool_call["id"]
                args = None

                try:
                    args = json.loads(arguments)

                    if not isinstance(args, dict):
                        raise ValueError(
                            "Tool arguments must be a JSON object.",
                        )

                    tool = self._tools_by_name.get(name)

                    if tool is None:
                        raise ValueError(f"Unknown tool: {name}")

                    for guardrail in self._guardrails:
                        guardrail.check(tool_call=tool_call)

                    result = await tool.execute(args)

                except asyncio.CancelledError:
                    raise
                except Exception as error:
                    result = {
                        "error_type": type(error).__name__,
                        "error": str(error),
                    }

                    sequence += 1
                    await self._queue.put(
                        {
                            "type": "log",
                            "data": {
                                "level": "error",
                                "source": "tool",
                                "event": "execution_failed",
                                "message": "Tool execution failed",
                                "timestamp": datetime.now(UTC).isoformat(),
                                "trace_id": trace_id,
                                "sequence": sequence,
                                "elapsed_sec": round(
                                    perf_counter() - started_at,
                                    3,
                                ),
                                "details": {
                                    "id": tool_call_id,
                                    "name": name,
                                    "arguments": (args if args is not None else arguments),
                                    "error_type": type(error).__name__,
                                    "error": str(error),
                                },
                            },
                        },
                    )

                messages.append(
                    {
                        "role": Roles.TOOL,
                        "tool_call_id": tool_call_id,
                        "content": json.dumps(
                            result,
                            ensure_ascii=False,
                            default=str,
                        ),
                    },
                )

            if not tool_calls:
                break

        messages.append(
            {
                "role": Roles.USER,
                "content": self._prompt_provider.final_user,
            },
        )

        final_started_at = perf_counter()

        try:
            completion = await self._llm_client.create(
                messages=messages.copy(),
                tools=tool_schemas or None,
            )
        except asyncio.CancelledError:
            raise
        except Exception as error:
            sequence += 1
            await self._queue.put(
                {
                    "type": "log",
                    "data": {
                        "level": "error",
                        "source": "llm",
                        "event": "final_request_failed",
                        "message": "Final LLM request failed",
                        "timestamp": datetime.now(UTC).isoformat(),
                        "trace_id": trace_id,
                        "sequence": sequence,
                        "elapsed_sec": round(
                            perf_counter() - started_at,
                            3,
                        ),
                        "details": {
                            "error_type": type(error).__name__,
                            "error": str(error),
                        },
                    },
                },
            )
            raise

        response = completion["choices"][0]["message"]
        response["role"] = Roles(response["role"])
        response["content"] = response.get("content") or ""

        try:
            for parser in self._response_parsers:
                response = parser.parse(response)

            final = self._prompt_provider.parse_final_response(
                response["content"],
            )
        except Exception as error:
            sequence += 1
            await self._queue.put(
                {
                    "type": "log",
                    "data": {
                        "level": "error",
                        "source": "agent",
                        "event": "final_response_parsing_failed",
                        "message": "Final response parsing failed",
                        "timestamp": datetime.now(UTC).isoformat(),
                        "trace_id": trace_id,
                        "sequence": sequence,
                        "elapsed_sec": round(
                            perf_counter() - started_at,
                            3,
                        ),
                        "details": {
                            "error_type": type(error).__name__,
                            "error": str(error),
                        },
                    },
                },
            )
            raise

        messages.append(response)

        usage = completion.get("usage") or {}
        metrics.append(
            {
                MetricNames.DURATION_SEC: (perf_counter() - final_started_at),
                MetricNames.REQUEST_TOKENS: usage.get(
                    "prompt_tokens",
                    0,
                ),
                MetricNames.RESPONSE_TOKENS: usage.get(
                    "completion_tokens",
                    0,
                ),
            },
        )

        sequence += 1
        await self._queue.put(
            {
                "type": "log",
                "data": {
                    "level": "info",
                    "source": "agent",
                    "event": "completed",
                    "message": "Agent completed",
                    "timestamp": datetime.now(UTC).isoformat(),
                    "trace_id": trace_id,
                    "sequence": sequence,
                    "elapsed_sec": round(
                        perf_counter() - started_at,
                        3,
                    ),
                    "details": {
                        "iterations": len(metrics) - 1,
                        "metrics": metrics,
                    },
                },
            },
        )

        return {
            "final": final,
            "messages": messages,
            "metrics": metrics,
        }
