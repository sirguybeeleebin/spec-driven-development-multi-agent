from __future__ import annotations

import asyncio
import json
from datetime import UTC, datetime
from time import perf_counter
from typing import Any, Protocol
from uuid import uuid4

from internal.models import MetricName, Role


class StreamWriter(Protocol):
    def write(self, data: bytes) -> None: ...

    async def drain(self) -> None: ...


class ChatCompletions(Protocol):
    async def create(
        self,
        *,
        model: str,
        messages: list[dict],
        tools: list[dict] | None = None,
        **kwargs: Any,
    ) -> Any: ...


class ResponseParser(Protocol):
    def parse(self, response: dict) -> dict: ...


class Tool(Protocol):
    @property
    def name(self) -> str: ...

    def get_openai_schema(self) -> dict: ...

    async def execute(self, args: dict) -> dict: ...


class Guardrail(Protocol):
    def check(self, *, tool_call: dict) -> None: ...


class PromptProvider(Protocol):
    @property
    def system(self) -> str: ...

    @property
    def final_user(self) -> str: ...

    def format_user(
        self,
        *,
        context: dict,
        skills: list[dict],
    ) -> str: ...

    def parse_final_response(self, response: str) -> dict: ...


class SkillRepository(Protocol):
    async def list(self) -> list[dict]: ...


class Agent:
    def __init__(
        self,
        *,
        client: ChatCompletions,
        model: str,
        opts: dict,
        tools: list[Tool],
        guardrails: list[Guardrail],
        prompt_provider: PromptProvider,
        skill_loader: SkillRepository,
        response_parsers: list[ResponseParser],
        writer: StreamWriter,
        num_iterations: int,
    ) -> None:
        self._client = client
        self._model = model
        self._opts = opts
        self._tools = tools
        self._tools_by_name = {tool.name: tool for tool in tools}
        self._guardrails = guardrails
        self._prompt_provider = prompt_provider
        self._skill_loader = skill_loader
        self._response_parsers = response_parsers
        self._writer = writer
        self._num_iterations = num_iterations

    async def run(self, context: dict) -> dict:
        started_at = perf_counter()
        trace_id = str(uuid4())
        sequence = 0

        async def send(
            *,
            level: str,
            source: str,
            event: str,
            message: str,
            details: dict | None = None,
        ) -> None:
            nonlocal sequence

            sequence += 1

            log_data = {
                "level": level,
                "source": source,
                "event": event,
                "message": message,
                "timestamp": datetime.now(UTC).isoformat(),
                "trace_id": trace_id,
                "sequence": sequence,
                "elapsed_sec": round(
                    perf_counter() - started_at,
                    3,
                ),
                "details": details or {},
            }

            self._writer.write(
                json.dumps(
                    {
                        "type": "log",
                        "data": log_data,
                    },
                    ensure_ascii=False,
                    default=str,
                ).encode()
                + b"\n"
            )

            await self._writer.drain()

        async def request_llm(
            *,
            messages: list[dict],
            tools: list[dict] | None,
            event_prefix: str,
            iteration: int | None = None,
        ) -> Any:
            request_started_at = perf_counter()

            await send(
                level="info",
                source="llm",
                event=f"{event_prefix}_request_started",
                message="LLM request started",
                details={
                    "model": self._model,
                    "iteration": iteration,
                    "stream": False,
                    "messages_count": len(messages),
                    "message_roles": [str(message.get("role")) for message in messages],
                    "messages_chars": sum(len(str(message.get("content") or "")) for message in messages),
                    "tools_count": len(tools or []),
                    "tool_names": [tool["function"]["name"] for tool in (tools or [])],
                    "options": self._opts,
                },
            )

            try:
                completion = await self._client.create(
                    model=self._model,
                    messages=messages,
                    tools=tools,
                    **{
                        **self._opts,
                        "stream": False,
                    },
                )

            except asyncio.CancelledError:
                await send(
                    level="warning",
                    source="llm",
                    event=f"{event_prefix}_request_cancelled",
                    message="LLM request cancelled",
                    details={
                        "iteration": iteration,
                        "duration_sec": round(
                            perf_counter() - request_started_at,
                            3,
                        ),
                    },
                )
                raise

            except Exception as error:
                await send(
                    level="error",
                    source="llm",
                    event=f"{event_prefix}_request_failed",
                    message="LLM request failed",
                    details={
                        "iteration": iteration,
                        "duration_sec": round(
                            perf_counter() - request_started_at,
                            3,
                        ),
                        "error_type": type(error).__name__,
                        "error": str(error),
                    },
                )
                raise

            await send(
                level="info",
                source="llm",
                event=f"{event_prefix}_response_received",
                message="LLM response received",
                details={
                    "iteration": iteration,
                    "response": completion.model_dump(),
                    "duration_sec": round(
                        perf_counter() - request_started_at,
                        3,
                    ),
                },
            )

            return completion

        await send(
            level="info",
            source="agent",
            event="started",
            message="Agent started",
            details={
                "model": self._model,
                "iterations_limit": self._num_iterations,
                "tools": list(self._tools_by_name),
                "guardrails_count": len(self._guardrails),
                "response_parsers": [type(parser).__name__ for parser in self._response_parsers],
            },
        )

        skills_started_at = perf_counter()

        await send(
            level="info",
            source="agent",
            event="skills_loading_started",
            message="Loading skills",
        )

        try:
            skills = await self._skill_loader.list()

        except asyncio.CancelledError:
            await send(
                level="warning",
                source="agent",
                event="skills_loading_cancelled",
                message="Skills loading cancelled",
            )
            raise

        except Exception as error:
            await send(
                level="error",
                source="agent",
                event="skills_loading_failed",
                message="Skills loading failed",
                details={
                    "error_type": type(error).__name__,
                    "error": str(error),
                },
            )
            raise

        await send(
            level="info",
            source="agent",
            event="skills_loading_completed",
            message="Skills loaded",
            details={
                "skills_count": len(skills),
                "duration_sec": round(
                    perf_counter() - skills_started_at,
                    3,
                ),
            },
        )

        prompt_started_at = perf_counter()

        await send(
            level="info",
            source="agent",
            event="prompt_preparation_started",
            message="Preparing user prompt",
        )

        try:
            user_prompt = self._prompt_provider.format_user(
                context=context,
                skills=skills,
            )

        except Exception as error:
            await send(
                level="error",
                source="agent",
                event="prompt_preparation_failed",
                message="User prompt preparation failed",
                details={
                    "error_type": type(error).__name__,
                    "error": str(error),
                },
            )
            raise

        messages = [
            {
                "role": Role.SYSTEM,
                "content": self._prompt_provider.system,
            },
            *context.get("history", [])[1:],
            {
                "role": Role.USER,
                "content": user_prompt,
            },
        ]

        await send(
            level="info",
            source="agent",
            event="context_prepared",
            message="Agent context prepared",
            details={
                "prompt_chars": len(user_prompt),
                "system_prompt_chars": len(
                    self._prompt_provider.system,
                ),
                "history_messages_count": len(
                    context.get("history", [])[1:],
                ),
                "messages_count": len(messages),
                "skills_count": len(skills),
                "duration_sec": round(
                    perf_counter() - prompt_started_at,
                    3,
                ),
            },
        )

        tools_started_at = perf_counter()

        await send(
            level="info",
            source="agent",
            event="tools_preparation_started",
            message="Preparing tools",
        )

        try:
            tool_schemas = [tool.get_openai_schema() for tool in self._tools]

        except Exception as error:
            await send(
                level="error",
                source="agent",
                event="tools_preparation_failed",
                message="Tool schema preparation failed",
                details={
                    "error_type": type(error).__name__,
                    "error": str(error),
                },
            )
            raise

        await send(
            level="info",
            source="agent",
            event="tools_loaded",
            message="Tools prepared",
            details={
                "tools": list(self._tools_by_name),
                "tools_count": len(tool_schemas),
                "guardrails_count": len(self._guardrails),
                "duration_sec": round(
                    perf_counter() - tools_started_at,
                    3,
                ),
            },
        )

        metrics = []

        for iteration in range(1, self._num_iterations + 1):
            iteration_started_at = perf_counter()

            await send(
                level="info",
                source="agent",
                event="iteration_started",
                message="Agent iteration started",
                details={
                    "iteration": iteration,
                    "total_iterations": self._num_iterations,
                    "messages_count": len(messages),
                },
            )

            completion = await request_llm(
                messages=messages,
                tools=tool_schemas or None,
                event_prefix="iteration",
                iteration=iteration,
            )

            choice = completion.choices[0]
            response = choice.message.model_dump()
            response["role"] = Role(response["role"])
            response["content"] = response.get("content") or ""

            for parser in self._response_parsers:
                parser_started_at = perf_counter()

                await send(
                    level="debug",
                    source="parser",
                    event="response_parsing_started",
                    message="Response parser started",
                    details={
                        "parser": type(parser).__name__,
                        "iteration": iteration,
                    },
                )

                response = parser.parse(response)

                await send(
                    level="debug",
                    source="parser",
                    event="response_parsing_completed",
                    message="Response parser completed",
                    details={
                        "parser": type(parser).__name__,
                        "iteration": iteration,
                        "duration_sec": round(
                            perf_counter() - parser_started_at,
                            3,
                        ),
                    },
                )

            messages.append(response)

            usage = completion.usage

            metrics.append(
                {
                    MetricName.DURATION_SEC: (perf_counter() - iteration_started_at),
                    MetricName.REQUEST_TOKENS: (usage.prompt_tokens if usage else 0),
                    MetricName.RESPONSE_TOKENS: (usage.completion_tokens if usage else 0),
                }
            )

            tool_calls = response.get("tool_calls", [])

            await send(
                level="info",
                source="agent",
                event="response_received",
                message="Agent response received",
                details={
                    "iteration": iteration,
                    "response": response,
                    "tool_calls_count": len(tool_calls),
                    "tool_names": [call["function"]["name"] for call in tool_calls],
                    "has_content": bool(response["content"]),
                    "content_chars": len(response["content"]),
                    "finish_reason": choice.finish_reason,
                },
            )

            for tool_call in tool_calls:
                name = tool_call["function"]["name"]
                arguments = tool_call["function"]["arguments"]
                tool_call_id = tool_call["id"]
                tool_started_at = perf_counter()
                args = None
                execution_started_at = None

                await send(
                    level="info",
                    source="tool",
                    event="execution_started",
                    message="Tool execution started",
                    details={
                        "id": tool_call_id,
                        "name": name,
                        "iteration": iteration,
                        "arguments": arguments,
                    },
                )

                try:
                    args = json.loads(arguments)

                    if not isinstance(args, dict):
                        raise ValueError(
                            "Tool arguments must be a JSON object.",
                        )

                    tool = self._tools_by_name.get(name)

                    if tool is None:
                        raise ValueError(
                            f"Unknown tool: {name}",
                        )

                    for guardrail in self._guardrails:
                        guardrail_started_at = perf_counter()

                        await send(
                            level="debug",
                            source="guardrail",
                            event="check_started",
                            message="Guardrail check started",
                            details={
                                "tool": name,
                                "guardrail": type(guardrail).__name__,
                                "tool_call_id": tool_call_id,
                            },
                        )

                        guardrail.check(tool_call=tool_call)

                        await send(
                            level="debug",
                            source="guardrail",
                            event="check_completed",
                            message="Guardrail check completed",
                            details={
                                "tool": name,
                                "guardrail": type(guardrail).__name__,
                                "tool_call_id": tool_call_id,
                                "duration_sec": round(
                                    perf_counter() - guardrail_started_at,
                                    3,
                                ),
                            },
                        )

                    execution_started_at = perf_counter()

                    await send(
                        level="debug",
                        source="tool",
                        event="execution_invoked",
                        message="Invoking tool",
                        details={
                            "name": name,
                            "tool_call_id": tool_call_id,
                            "arguments": args,
                        },
                    )

                    result = await tool.execute(args)

                    await send(
                        level="info",
                        source="tool",
                        event="execution_completed",
                        message="Tool execution completed",
                        details={
                            "id": tool_call_id,
                            "name": name,
                            "arguments": args,
                            "result": result,
                            "execution_duration_sec": round(
                                perf_counter() - execution_started_at,
                                3,
                            ),
                            "duration_sec": round(
                                perf_counter() - tool_started_at,
                                3,
                            ),
                        },
                    )

                except asyncio.CancelledError:
                    await send(
                        level="warning",
                        source="tool",
                        event="execution_cancelled",
                        message="Tool execution cancelled",
                        details={
                            "id": tool_call_id,
                            "name": name,
                            "arguments": (args if args is not None else arguments),
                            "duration_sec": round(
                                perf_counter() - tool_started_at,
                                3,
                            ),
                        },
                    )
                    raise

                except Exception as error:
                    result = {
                        "error_type": type(error).__name__,
                        "error": str(error),
                    }

                    await send(
                        level="error",
                        source="tool",
                        event="execution_failed",
                        message="Tool execution failed",
                        details={
                            "id": tool_call_id,
                            "name": name,
                            "arguments": (args if args is not None else arguments),
                            "error_type": type(error).__name__,
                            "error": str(error),
                            "duration_sec": round(
                                perf_counter() - tool_started_at,
                                3,
                            ),
                        },
                    )

                await send(
                    level="info" if "error_type" not in result else "error",
                    source="tool",
                    event="response_received",
                    message="Tool response received",
                    details={
                        "tool_call": tool_call,
                        "result": result,
                    },
                )

                messages.append(
                    {
                        "role": Role.TOOL,
                        "tool_call_id": tool_call_id,
                        "content": json.dumps(
                            result,
                            ensure_ascii=False,
                            default=str,
                        ),
                    }
                )

                await send(
                    level="debug",
                    source="agent",
                    event="tool_result_added_to_context",
                    message="Tool result added to conversation",
                    details={
                        "tool_call_id": tool_call_id,
                        "tool": name,
                        "messages_count": len(messages),
                    },
                )

            if not tool_calls:
                await send(
                    level="info",
                    source="agent",
                    event="iterations_completed",
                    message="No more tool calls",
                    details={
                        "iteration": iteration,
                        "duration_sec": round(
                            perf_counter() - iteration_started_at,
                            3,
                        ),
                    },
                )
                break

            await send(
                level="info",
                source="agent",
                event="iteration_completed",
                message="Agent iteration completed",
                details={
                    "iteration": iteration,
                    "duration_sec": round(
                        perf_counter() - iteration_started_at,
                        3,
                    ),
                    "messages_count": len(messages),
                    "tool_calls_count": len(tool_calls),
                },
            )

        await send(
            level="info",
            source="agent",
            event="final_prompt_preparation_started",
            message="Preparing final prompt",
            details={
                "messages_count": len(messages),
            },
        )

        messages.append(
            {
                "role": Role.USER,
                "content": self._prompt_provider.final_user,
            }
        )

        await send(
            level="info",
            source="agent",
            event="final_prompt_prepared",
            message="Final prompt prepared",
            details={
                "messages_count": len(messages),
                "final_prompt_chars": len(
                    self._prompt_provider.final_user,
                ),
            },
        )

        final_started_at = perf_counter()

        completion = await request_llm(
            messages=messages,
            tools=tool_schemas or None,
            event_prefix="final",
        )

        response = completion.choices[0].message.model_dump()
        response["role"] = Role(response["role"])
        response["content"] = response.get("content") or ""

        for parser in self._response_parsers:
            parser_started_at = perf_counter()

            await send(
                level="debug",
                source="parser",
                event="final_response_parsing_started",
                message="Final response parser started",
                details={
                    "parser": type(parser).__name__,
                },
            )

            response = parser.parse(response)

            await send(
                level="debug",
                source="parser",
                event="final_response_parsing_completed",
                message="Final response parser completed",
                details={
                    "parser": type(parser).__name__,
                    "duration_sec": round(
                        perf_counter() - parser_started_at,
                        3,
                    ),
                },
            )

        messages.append(response)

        usage = completion.usage

        metrics.append(
            {
                MetricName.DURATION_SEC: (perf_counter() - final_started_at),
                MetricName.REQUEST_TOKENS: (usage.prompt_tokens if usage else 0),
                MetricName.RESPONSE_TOKENS: (usage.completion_tokens if usage else 0),
            }
        )

        await send(
            level="info",
            source="agent",
            event="final_response_parsing_started",
            message="Parsing final agent result",
            details={
                "response": response,
                "content_chars": len(response["content"]),
            },
        )

        try:
            final = self._prompt_provider.parse_final_response(
                response["content"],
            )

        except Exception as error:
            await send(
                level="error",
                source="agent",
                event="final_response_parsing_failed",
                message="Final response parsing failed",
                details={
                    "error_type": type(error).__name__,
                    "error": str(error),
                },
            )
            raise

        await send(
            level="info",
            source="agent",
            event="result_received",
            message="Agent result received",
            details={
                "result": final,
            },
        )

        await send(
            level="info",
            source="agent",
            event="completed",
            message="Agent completed",
            details={
                "duration_sec": round(
                    perf_counter() - started_at,
                    3,
                ),
                "iterations": len(metrics) - 1,
                "metrics": metrics,
            },
        )

        return {
            "final": final,
            "messages": messages,
            "metrics": metrics,
        }
