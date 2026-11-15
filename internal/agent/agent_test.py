from __future__ import annotations

import asyncio
import json
from copy import deepcopy
from types import SimpleNamespace
from typing import Any

import pytest

from internal.agent import Agent
from internal.models import Role


class FakeWriter:
    def __init__(self) -> None:
        self.messages = []
        self.drain_count = 0

    def write(self, data: bytes) -> None:
        self.messages.append(json.loads(data))

    async def drain(self) -> None:
        self.drain_count += 1


class FakeChatCompletions:
    def __init__(self, responses: list[Any]) -> None:
        self.responses = responses
        self.calls = []

    async def create(
        self,
        *,
        model: str,
        messages: list[dict],
        tools: list[dict] | None = None,
        **kwargs: Any,
    ) -> Any:
        self.calls.append(
            {
                "model": model,
                "messages": deepcopy(messages),
                "tools": deepcopy(tools),
                **kwargs,
            }
        )

        response = self.responses.pop(0)

        if isinstance(response, BaseException):
            raise response

        return response


class FakeSkillRepository:
    def __init__(
        self,
        skills: list[dict] | None = None,
        error: Exception | None = None,
    ) -> None:
        self.skills = skills if skills is not None else [{"name": "test-skill", "content": "Skill content"}]
        self.error = error

    async def list(self) -> list[dict]:
        if self.error:
            raise self.error

        return self.skills


class FakePromptProvider:
    def __init__(
        self,
        *,
        format_error: Exception | None = None,
        parse_error: Exception | None = None,
    ) -> None:
        self.format_error = format_error
        self.parse_error = parse_error
        self.format_calls = []

    @property
    def system(self) -> str:
        return "System prompt"

    @property
    def final_user(self) -> str:
        return "Return final result"

    def format_user(
        self,
        *,
        context: dict,
        skills: list[dict],
    ) -> str:
        self.format_calls.append(
            {
                "context": context,
                "skills": skills,
            }
        )

        if self.format_error:
            raise self.format_error

        return "User prompt"

    def parse_final_response(self, response: str) -> dict:
        if self.parse_error:
            raise self.parse_error

        return {"result": response}


class FakeResponseParser:
    def __init__(self, error: Exception | None = None) -> None:
        self.error = error
        self.calls = []

    def parse(self, response: dict) -> dict:
        self.calls.append(response)

        if self.error:
            raise self.error

        return response


class FakeTool:
    name = "test_tool"

    def __init__(
        self,
        result: dict | None = None,
        error: Exception | None = None,
        schema_error: Exception | None = None,
    ) -> None:
        self.result = result if result is not None else {"success": True}
        self.error = error
        self.schema_error = schema_error
        self.calls = []

    def get_openai_schema(self) -> dict:
        if self.schema_error:
            raise self.schema_error

        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": "Test tool",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "value": {"type": "string"},
                    },
                    "required": ["value"],
                },
            },
        }

    async def execute(self, args: dict) -> dict:
        self.calls.append(args)

        if self.error:
            raise self.error

        return self.result


class FakeGuardrail:
    def __init__(self, error: Exception | None = None) -> None:
        self.error = error
        self.calls = []

    def check(self, *, tool_call: dict) -> None:
        self.calls.append(tool_call)

        if self.error:
            raise self.error


def completion(
    content: str,
    *,
    role: str = "assistant",
    tool_calls: list[dict] | None = None,
    prompt_tokens: int = 10,
    completion_tokens: int = 5,
    finish_reason: str | None = None,
):
    message_data = {
        "role": role,
        "content": content,
    }

    if tool_calls is not None:
        message_data["tool_calls"] = tool_calls

    message = SimpleNamespace(
        model_dump=lambda exclude_none=True: message_data,
    )

    usage = SimpleNamespace(
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        total_tokens=prompt_tokens + completion_tokens,
    )

    completion_data = {
        "choices": [
            {
                "message": message_data,
                "finish_reason": (finish_reason or ("tool_calls" if tool_calls else "stop")),
            }
        ],
        "usage": {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": prompt_tokens + completion_tokens,
        },
    }

    return SimpleNamespace(
        choices=[
            SimpleNamespace(
                message=message,
                finish_reason=(finish_reason or ("tool_calls" if tool_calls else "stop")),
            )
        ],
        usage=usage,
        model_dump=lambda: completion_data,
    )


def tool_call(
    *,
    name: str = "test_tool",
    arguments: str = '{"value": "test"}',
    call_id: str = "call_123",
) -> dict:
    return {
        "id": call_id,
        "type": "function",
        "function": {
            "name": name,
            "arguments": arguments,
        },
    }


def get_logs(writer: FakeWriter) -> list[dict]:
    return [message["data"] for message in writer.messages if message["type"] == "log"]


def get_events(writer: FakeWriter) -> list[str]:
    return [log["event"] for log in get_logs(writer)]


def get_tool_messages(messages: list[dict]) -> list[dict]:
    return [message for message in messages if message.get("role") == "tool"]


def create_agent(
    *,
    responses: list[Any],
    tools: list | None = None,
    guardrails: list | None = None,
    response_parsers: list | None = None,
    prompt_provider: FakePromptProvider | None = None,
    skill_loader: FakeSkillRepository | None = None,
    num_iterations: int = 3,
):
    writer = FakeWriter()
    client = FakeChatCompletions(responses)

    agent = Agent(
        client=client,
        model="test-model",
        opts={"temperature": 0},
        tools=tools or [],
        guardrails=guardrails or [],
        prompt_provider=prompt_provider or FakePromptProvider(),
        skill_loader=skill_loader or FakeSkillRepository(),
        response_parsers=(response_parsers if response_parsers is not None else [FakeResponseParser()]),
        writer=writer,
        num_iterations=num_iterations,
    )

    return agent, client, writer


@pytest.mark.asyncio
async def test_run_without_tool_calls():
    agent, client, writer = create_agent(
        responses=[
            completion("Intermediate response"),
            completion('{"answer": "42"}'),
        ],
    )

    result = await agent.run({"history": []})

    assert result["final"] == {"result": '{"answer": "42"}'}
    assert len(result["metrics"]) == 2
    assert len(client.calls) == 2

    events = get_events(writer)

    assert "started" in events
    assert "skills_loading_started" in events
    assert "skills_loading_completed" in events
    assert "prompt_preparation_started" in events
    assert "context_prepared" in events
    assert "tools_preparation_started" in events
    assert "tools_loaded" in events
    assert "iteration_started" in events
    assert "iteration_request_started" in events
    assert "iteration_response_received" in events
    assert "response_received" in events
    assert "iterations_completed" in events
    assert "final_prompt_preparation_started" in events
    assert "final_prompt_prepared" in events
    assert "final_request_started" in events
    assert "final_response_received" in events
    assert "result_received" in events
    assert "completed" in events

    assert "request_completed" not in events
    assert "request_started" not in events
    assert "request_failed" not in events


@pytest.mark.asyncio
async def test_run_with_tool_calls():
    tool = FakeTool(result={"output": "tool result"})
    guardrail = FakeGuardrail()

    agent, client, writer = create_agent(
        responses=[
            completion("", tool_calls=[tool_call()]),
            completion("No more tool calls"),
            completion('{"answer": "done"}'),
        ],
        tools=[tool],
        guardrails=[guardrail],
    )

    result = await agent.run({"history": []})

    assert result["final"] == {"result": '{"answer": "done"}'}
    assert tool.calls == [{"value": "test"}]
    assert len(guardrail.calls) == 1
    assert len(client.calls) == 3

    tool_messages = get_tool_messages(result["messages"])

    assert len(tool_messages) == 1
    assert tool_messages[0]["tool_call_id"] == "call_123"
    assert json.loads(tool_messages[0]["content"]) == {
        "output": "tool result",
    }

    events = get_events(writer)

    assert "execution_started" in events
    assert "execution_invoked" in events
    assert "execution_completed" in events
    assert "response_received" in events
    assert "tool_result_added_to_context" in events
    assert "result_received" in events


@pytest.mark.asyncio
async def test_run_logs_llm_request_failure():
    agent, _, writer = create_agent(
        responses=[RuntimeError("LLM request failed")],
    )

    with pytest.raises(RuntimeError, match="LLM request failed"):
        await agent.run({"history": []})

    logs = [log for log in get_logs(writer) if log["event"] == "iteration_request_failed"]

    assert len(logs) == 1
    assert logs[0]["level"] == "error"
    assert logs[0]["source"] == "llm"
    assert logs[0]["details"]["error"] == "LLM request failed"
    assert logs[0]["details"]["error_type"] == "RuntimeError"


@pytest.mark.asyncio
async def test_run_logs_llm_request_cancellation():
    agent, _, writer = create_agent(
        responses=[asyncio.CancelledError()],
    )

    with pytest.raises(asyncio.CancelledError):
        await agent.run({"history": []})

    events = get_events(writer)

    assert "iteration_request_started" in events
    assert "iteration_request_cancelled" in events
    assert "iteration_request_failed" not in events


@pytest.mark.asyncio
async def test_run_logs_tool_execution_failure():
    tool = FakeTool()
    guardrail = FakeGuardrail(
        error=ValueError("Guardrail rejected tool call"),
    )

    agent, _, writer = create_agent(
        responses=[
            completion("", tool_calls=[tool_call()]),
            completion("No more tool calls"),
            completion('{"answer": "done"}'),
        ],
        tools=[tool],
        guardrails=[guardrail],
    )

    result = await agent.run({"history": []})

    assert result["final"] == {"result": '{"answer": "done"}'}
    assert tool.calls == []

    tool_messages = get_tool_messages(result["messages"])

    assert len(tool_messages) == 1
    assert json.loads(tool_messages[0]["content"]) == {
        "error_type": "ValueError",
        "error": "Guardrail rejected tool call",
    }

    events = get_events(writer)

    assert "check_started" in events
    assert "execution_started" in events
    assert "execution_failed" in events
    assert "result_received" in events


@pytest.mark.asyncio
async def test_run_logs_tool_execution_exception():
    tool = FakeTool(
        error=RuntimeError("Tool execution failed"),
    )

    agent, _, writer = create_agent(
        responses=[
            completion("", tool_calls=[tool_call()]),
            completion("No more tool calls"),
            completion('{"answer": "done"}'),
        ],
        tools=[tool],
    )

    result = await agent.run({"history": []})

    assert tool.calls == [{"value": "test"}]

    tool_messages = get_tool_messages(result["messages"])

    assert json.loads(tool_messages[0]["content"]) == {
        "error_type": "RuntimeError",
        "error": "Tool execution failed",
    }

    assert "execution_failed" in get_events(writer)


@pytest.mark.asyncio
async def test_run_logs_tool_execution_cancellation():
    tool = FakeTool(error=asyncio.CancelledError())

    agent, _, writer = create_agent(
        responses=[
            completion("", tool_calls=[tool_call()]),
        ],
        tools=[tool],
    )

    with pytest.raises(asyncio.CancelledError):
        await agent.run({"history": []})

    events = get_events(writer)

    assert "execution_started" in events
    assert "execution_invoked" in events
    assert "execution_cancelled" in events
    assert "execution_failed" not in events


@pytest.mark.asyncio
async def test_run_logs_unknown_tool():
    agent, _, writer = create_agent(
        responses=[
            completion(
                "",
                tool_calls=[tool_call(name="unknown_tool")],
            ),
            completion("No more tool calls"),
            completion('{"answer": "done"}'),
        ],
    )

    result = await agent.run({"history": []})

    assert result["final"] == {"result": '{"answer": "done"}'}

    tool_messages = get_tool_messages(result["messages"])

    assert json.loads(tool_messages[0]["content"]) == {
        "error_type": "ValueError",
        "error": "Unknown tool: unknown_tool",
    }

    assert "execution_failed" in get_events(writer)


@pytest.mark.asyncio
async def test_run_rejects_non_object_tool_arguments():
    agent, _, writer = create_agent(
        responses=[
            completion(
                "",
                tool_calls=[
                    tool_call(arguments='["not", "an", "object"]'),
                ],
            ),
            completion("No more tool calls"),
            completion('{"answer": "done"}'),
        ],
        tools=[FakeTool()],
    )

    result = await agent.run({"history": []})

    assert result["final"] == {"result": '{"answer": "done"}'}

    tool_messages = get_tool_messages(result["messages"])

    assert json.loads(tool_messages[0]["content"]) == {
        "error_type": "ValueError",
        "error": "Tool arguments must be a JSON object.",
    }

    assert "execution_failed" in get_events(writer)


@pytest.mark.asyncio
async def test_run_logs_invalid_tool_arguments():
    agent, _, writer = create_agent(
        responses=[
            completion(
                "",
                tool_calls=[tool_call(arguments="invalid json")],
            ),
            completion("No more tool calls"),
            completion('{"answer": "done"}'),
        ],
        tools=[FakeTool()],
    )

    result = await agent.run({"history": []})

    tool_messages = get_tool_messages(result["messages"])

    assert json.loads(tool_messages[0]["content"]) == {
        "error_type": "JSONDecodeError",
        "error": "Expecting value: line 1 column 1 (char 0)",
    }

    assert "execution_failed" in get_events(writer)


@pytest.mark.asyncio
async def test_run_passes_stream_false_to_client():
    agent, client, _ = create_agent(
        responses=[
            completion("Intermediate response"),
            completion('{"answer": "42"}'),
        ],
    )

    await agent.run({"history": []})

    assert len(client.calls) == 2

    for call in client.calls:
        assert call["stream"] is False
        assert call["model"] == "test-model"
        assert call["temperature"] == 0


@pytest.mark.asyncio
async def test_run_includes_history_except_first_message():
    agent, client, _ = create_agent(
        responses=[
            completion("Intermediate response"),
            completion('{"answer": "42"}'),
        ],
    )

    history = [
        {"role": "system", "content": "Old system prompt"},
        {"role": "user", "content": "Previous user message"},
        {"role": "assistant", "content": "Previous assistant message"},
    ]

    await agent.run({"history": history})

    assert client.calls[0]["messages"] == [
        {
            "role": "system",
            "content": "System prompt",
        },
        history[1],
        history[2],
        {
            "role": "user",
            "content": "User prompt",
        },
    ]


@pytest.mark.asyncio
async def test_run_returns_messages_and_metrics():
    agent, _, _ = create_agent(
        responses=[
            completion(
                "Intermediate response",
                prompt_tokens=12,
                completion_tokens=6,
            ),
            completion(
                '{"answer": "42"}',
                prompt_tokens=20,
                completion_tokens=8,
            ),
        ],
    )

    result = await agent.run({"history": []})

    assert set(result) == {"final", "messages", "metrics"}
    assert len(result["messages"]) == 5
    assert len(result["metrics"]) == 2

    assert result["metrics"][0]["request_tokens"] == 12
    assert result["metrics"][0]["response_tokens"] == 6
    assert result["metrics"][1]["request_tokens"] == 20
    assert result["metrics"][1]["response_tokens"] == 8


@pytest.mark.asyncio
async def test_run_does_not_exceed_num_iterations():
    agent, client, writer = create_agent(
        responses=[
            completion("", tool_calls=[tool_call()]),
            completion(
                "",
                tool_calls=[tool_call(call_id="call_456")],
            ),
            completion('{"answer": "done"}'),
        ],
        tools=[FakeTool()],
        num_iterations=2,
    )

    await agent.run({"history": []})

    assert len(client.calls) == 3

    iteration_started = [log for log in get_logs(writer) if log["event"] == "iteration_started"]

    assert len(iteration_started) == 2


@pytest.mark.asyncio
async def test_run_logs_skills_loading_failure():
    agent, client, writer = create_agent(
        responses=[],
        skill_loader=FakeSkillRepository(
            error=RuntimeError("Skills loading failed"),
        ),
    )

    with pytest.raises(RuntimeError, match="Skills loading failed"):
        await agent.run({"history": []})

    assert client.calls == []

    logs = [log for log in get_logs(writer) if log["event"] == "skills_loading_failed"]

    assert len(logs) == 1
    assert logs[0]["level"] == "error"
    assert logs[0]["details"]["error_type"] == "RuntimeError"


@pytest.mark.asyncio
async def test_run_logs_skills_loading_cancellation():
    class CancelledSkillRepository:
        async def list(self) -> list[dict]:
            raise asyncio.CancelledError()

    agent, client, writer = create_agent(
        responses=[],
        skill_loader=CancelledSkillRepository(),
    )

    with pytest.raises(asyncio.CancelledError):
        await agent.run({"history": []})

    assert client.calls == []
    assert "skills_loading_cancelled" in get_events(writer)
    assert "skills_loading_failed" not in get_events(writer)


@pytest.mark.asyncio
async def test_run_logs_prompt_preparation_failure():
    agent, client, writer = create_agent(
        responses=[],
        prompt_provider=FakePromptProvider(
            format_error=ValueError("Prompt preparation failed"),
        ),
    )

    with pytest.raises(ValueError, match="Prompt preparation failed"):
        await agent.run({"history": []})

    assert client.calls == []

    logs = [log for log in get_logs(writer) if log["event"] == "prompt_preparation_failed"]

    assert len(logs) == 1
    assert logs[0]["level"] == "error"
    assert logs[0]["details"]["error_type"] == "ValueError"


@pytest.mark.asyncio
async def test_run_passes_context_and_skills_to_prompt_provider():
    prompt_provider = FakePromptProvider()
    skill_loader = FakeSkillRepository(
        skills=[
            {"name": "first", "content": "First skill"},
            {"name": "second", "content": "Second skill"},
        ],
    )

    context = {
        "history": [],
        "task_id": "001",
    }

    agent, _, _ = create_agent(
        responses=[
            completion("Intermediate response"),
            completion('{"answer": "42"}'),
        ],
        prompt_provider=prompt_provider,
        skill_loader=skill_loader,
    )

    await agent.run(context)

    assert prompt_provider.format_calls == [
        {
            "context": context,
            "skills": [
                {"name": "first", "content": "First skill"},
                {"name": "second", "content": "Second skill"},
            ],
        }
    ]


@pytest.mark.asyncio
async def test_run_passes_empty_skills_to_prompt_provider():
    prompt_provider = FakePromptProvider()
    skill_loader = FakeSkillRepository(skills=[])

    agent, _, _ = create_agent(
        responses=[
            completion("Intermediate response"),
            completion('{"answer": "42"}'),
        ],
        prompt_provider=prompt_provider,
        skill_loader=skill_loader,
    )

    await agent.run({"history": []})

    assert prompt_provider.format_calls[0]["skills"] == []


@pytest.mark.asyncio
async def test_run_logs_tool_schema_preparation_failure():
    tool = FakeTool(
        schema_error=RuntimeError("Schema preparation failed"),
    )

    agent, client, writer = create_agent(
        responses=[],
        tools=[tool],
    )

    with pytest.raises(RuntimeError, match="Schema preparation failed"):
        await agent.run({"history": []})

    assert client.calls == []

    logs = [log for log in get_logs(writer) if log["event"] == "tools_preparation_failed"]

    assert len(logs) == 1
    assert logs[0]["level"] == "error"
    assert logs[0]["details"]["error_type"] == "RuntimeError"


@pytest.mark.asyncio
async def test_run_logs_response_parser_failure():
    parser = FakeResponseParser(
        error=ValueError("Response parsing failed"),
    )

    agent, _, writer = create_agent(
        responses=[completion("Intermediate response")],
        response_parsers=[parser],
    )

    with pytest.raises(ValueError, match="Response parsing failed"):
        await agent.run({"history": []})

    assert len(parser.calls) == 1
    assert "response_parsing_started" in get_events(writer)
    assert "response_parsing_completed" not in get_events(writer)


@pytest.mark.asyncio
async def test_run_logs_final_response_parsing_failure():
    prompt_provider = FakePromptProvider(
        parse_error=ValueError("Invalid final response"),
    )

    agent, _, writer = create_agent(
        responses=[
            completion("Intermediate response"),
            completion('{"answer": "42"}'),
        ],
        prompt_provider=prompt_provider,
    )

    with pytest.raises(ValueError, match="Invalid final response"):
        await agent.run({"history": []})

    logs = [log for log in get_logs(writer) if log["event"] == "final_response_parsing_failed"]

    assert len(logs) == 1
    assert logs[0]["level"] == "error"
    assert logs[0]["details"]["error_type"] == "ValueError"


@pytest.mark.asyncio
async def test_run_logs_contain_trace_id_and_incrementing_sequence():
    agent, _, writer = create_agent(
        responses=[
            completion("Intermediate response"),
            completion('{"answer": "42"}'),
        ],
    )

    await agent.run({"history": []})

    logs = get_logs(writer)

    assert logs
    assert all(log["trace_id"] for log in logs)
    assert len({log["trace_id"] for log in logs}) == 1
    assert [log["sequence"] for log in logs] == list(
        range(1, len(logs) + 1),
    )


@pytest.mark.asyncio
async def test_run_drains_writer_after_every_log():
    agent, _, writer = create_agent(
        responses=[
            completion("Intermediate response"),
            completion('{"answer": "42"}'),
        ],
    )

    await agent.run({"history": []})

    assert writer.drain_count == len(writer.messages)


@pytest.mark.asyncio
async def test_run_logs_request_details():
    agent, client, writer = create_agent(
        responses=[
            completion("Intermediate response"),
            completion('{"answer": "42"}'),
        ],
    )

    await agent.run({"history": []})

    request_logs = [log for log in get_logs(writer) if log["event"] == "iteration_request_started"]

    assert len(request_logs) == 1

    details = request_logs[0]["details"]

    assert details["model"] == "test-model"
    assert details["iteration"] == 1
    assert details["stream"] is False
    assert details["messages_count"] == 2
    assert details["message_roles"] == [
        str(Role.SYSTEM),
        str(Role.USER),
    ]
    assert details["tools_count"] == 0
    assert details["tool_names"] == []
    assert details["options"] == {"temperature": 0}

    assert client.calls[0]["stream"] is False


@pytest.mark.asyncio
async def test_run_uses_empty_tool_list_as_none_in_llm_request():
    agent, client, _ = create_agent(
        responses=[
            completion("Intermediate response"),
            completion('{"answer": "42"}'),
        ],
        tools=[],
    )

    await agent.run({"history": []})

    assert client.calls[0]["tools"] is None
    assert client.calls[1]["tools"] is None


@pytest.mark.asyncio
async def test_run_records_zero_tokens_when_usage_is_missing():
    first = completion("Intermediate response")
    second = completion('{"answer": "42"}')

    first.usage = None
    second.usage = None

    agent, _, _ = create_agent(
        responses=[first, second],
    )

    result = await agent.run({"history": []})

    assert len(result["metrics"]) == 2

    for metric in result["metrics"]:
        assert metric["request_tokens"] == 0
        assert metric["response_tokens"] == 0
        assert metric["duration_sec"] >= 0
