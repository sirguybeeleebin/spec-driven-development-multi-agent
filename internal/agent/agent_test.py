from __future__ import annotations

import asyncio
import json
from unittest.mock import AsyncMock, Mock

import pytest

from internal.agent.agent import Agent


class FakeQueue:
    def __init__(self) -> None:
        self.put = AsyncMock()


class FakeLLMClient:
    def __init__(self, *completions: dict) -> None:
        self.model = "test-model"
        self.create = AsyncMock(side_effect=completions)


class FakeSkillRepository:
    def __init__(self, skills: list[dict] | None = None) -> None:
        self.list = AsyncMock(return_value=skills or [])


class FakePromptProvider:
    system = "System prompt"
    final_user = "Return final JSON"

    def __init__(self) -> None:
        self.format_user = Mock(return_value="User prompt")
        self.parse_final_response = Mock(
            side_effect=lambda response: json.loads(response),
        )


class FakeResponseParser:
    def __init__(self) -> None:
        self.parse = Mock(side_effect=lambda response: response)


class FakeTool:
    name = "test_tool"

    def __init__(self, result: dict | None = None) -> None:
        self.get_openai_schema = Mock(
            return_value={
                "type": "function",
                "function": {
                    "name": self.name,
                    "parameters": {"type": "object"},
                },
            },
        )
        self.execute = AsyncMock(return_value=result or {"success": True})


class FakeGuardrail:
    def __init__(self, error: Exception | None = None) -> None:
        self.check = Mock()
        if error is not None:
            self.check.side_effect = error


def completion(
    content: str | None = None,
    *,
    tool_calls: list[dict] | None = None,
    prompt_tokens: int = 10,
    completion_tokens: int = 5,
) -> dict:
    return {
        "choices": [
            {
                "message": {
                    "role": "assistant",
                    "content": content,
                    "tool_calls": tool_calls or [],
                },
            },
        ],
        "usage": {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
        },
    }


def tool_call(
    *,
    name: str = "test_tool",
    arguments: str = '{"value": 1}',
    call_id: str = "call-1",
) -> dict:
    return {
        "id": call_id,
        "type": "function",
        "function": {
            "name": name,
            "arguments": arguments,
        },
    }


@pytest.fixture
def context() -> dict:
    return {"task_id": "task-1", "goal": "Test agent"}


@pytest.fixture
def queue() -> FakeQueue:
    return FakeQueue()


@pytest.fixture
def prompt_provider() -> FakePromptProvider:
    return FakePromptProvider()


@pytest.fixture
def skill_repository() -> FakeSkillRepository:
    return FakeSkillRepository(
        [{"name": "python", "content": "Python skill"}],
    )


def create_agent(
    *,
    llm_client: FakeLLMClient,
    queue: FakeQueue,
    prompt_provider: FakePromptProvider | None = None,
    skill_repository: FakeSkillRepository | None = None,
    tools: list[FakeTool] | None = None,
    guardrails: list[FakeGuardrail] | None = None,
    response_parsers: list[FakeResponseParser] | None = None,
    num_iterations: int = 3,
) -> Agent:
    return Agent(
        llm_client=llm_client,
        queue=queue,
        prompt_provider=prompt_provider or FakePromptProvider(),
        skill_repository=skill_repository or FakeSkillRepository(),
        tools=tools or [],
        guardrails=guardrails or [],
        response_parsers=response_parsers or [],
        num_iterations=num_iterations,
    )


@pytest.mark.asyncio
async def test_run_without_tool_calls(
    context: dict,
    queue: FakeQueue,
    prompt_provider: FakePromptProvider,
    skill_repository: FakeSkillRepository,
) -> None:
    final = {"summary": "Completed"}

    llm_client = FakeLLMClient(
        completion("Intermediate response"),
        completion(json.dumps(final)),
    )
    parser = FakeResponseParser()

    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
        prompt_provider=prompt_provider,
        skill_repository=skill_repository,
        response_parsers=[parser],
    )

    result = await agent.run(context)

    assert result["final"] == final
    assert len(result["messages"]) == 5
    assert len(result["metrics"]) == 2

    assert result["messages"][0] == {
        "role": "system",
        "content": "System prompt",
    }
    assert result["messages"][1] == {
        "role": "user",
        "content": "User prompt",
    }
    assert result["messages"][2]["content"] == "Intermediate response"
    assert result["messages"][3] == {
        "role": "user",
        "content": "Return final JSON",
    }
    assert result["messages"][4]["content"] == json.dumps(final)

    assert llm_client.create.await_count == 2
    skill_repository.list.assert_awaited_once_with()
    prompt_provider.format_user.assert_called_once_with(
        context,
        [{"name": "python", "content": "Python skill"}],
    )
    prompt_provider.parse_final_response.assert_called_once_with(
        json.dumps(final),
    )

    assert parser.parse.call_count == 2

    assert queue.put.await_count == 2
    events = [call.args[0]["data"]["event"] for call in queue.put.await_args_list]
    assert events == ["started", "completed"]


@pytest.mark.asyncio
async def test_run_stops_after_first_iteration_without_tool_calls(
    context: dict,
    queue: FakeQueue,
) -> None:
    llm_client = FakeLLMClient(
        completion("Intermediate response"),
        completion('{"summary": "Done"}'),
    )

    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
        num_iterations=5,
    )

    await agent.run(context)

    assert llm_client.create.await_count == 2


@pytest.mark.asyncio
async def test_run_executes_tool_call(
    context: dict,
    queue: FakeQueue,
) -> None:
    tool = FakeTool({"result": "tool completed"})
    guardrail = FakeGuardrail()

    llm_client = FakeLLMClient(
        completion(
            tool_calls=[tool_call()],
        ),
        completion("Intermediate response"),
        completion('{"summary": "Done"}'),
    )

    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
        tools=[tool],
        guardrails=[guardrail],
    )

    result = await agent.run(context)

    assert result["final"] == {"summary": "Done"}
    assert llm_client.create.await_count == 3

    tool.execute.assert_awaited_once_with({"value": 1})
    guardrail.check.assert_called_once()

    tool_message = result["messages"][3]

    assert tool_message["role"] == "tool"
    assert tool_message["tool_call_id"] == "call-1"
    assert json.loads(tool_message["content"]) == {
        "result": "tool completed",
    }

    tool.get_openai_schema.assert_called_once()


@pytest.mark.asyncio
async def test_run_passes_tool_schemas_to_llm(
    context: dict,
    queue: FakeQueue,
) -> None:
    tool = FakeTool()

    llm_client = FakeLLMClient(
        completion("Intermediate response"),
        completion('{"summary": "Done"}'),
    )

    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
        tools=[tool],
    )

    await agent.run(context)

    expected_schemas = [tool.get_openai_schema.return_value]

    for call in llm_client.create.await_args_list:
        assert call.kwargs["tools"] == expected_schemas


@pytest.mark.asyncio
async def test_run_passes_none_when_no_tools(
    context: dict,
    queue: FakeQueue,
) -> None:
    llm_client = FakeLLMClient(
        completion("Intermediate response"),
        completion('{"summary": "Done"}'),
    )

    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
    )

    await agent.run(context)

    for call in llm_client.create.await_args_list:
        assert call.kwargs["tools"] is None


@pytest.mark.asyncio
async def test_run_handles_unknown_tool(
    context: dict,
    queue: FakeQueue,
) -> None:
    llm_client = FakeLLMClient(
        completion(
            tool_calls=[
                tool_call(name="unknown_tool"),
            ],
        ),
        completion("Intermediate response"),
        completion('{"summary": "Done"}'),
    )

    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
    )

    result = await agent.run(context)

    tool_message = result["messages"][3]
    tool_result = json.loads(tool_message["content"])

    assert tool_result["error_type"] == "ValueError"
    assert tool_result["error"] == "Unknown tool: unknown_tool"

    events = [call.args[0]["data"]["event"] for call in queue.put.await_args_list]
    assert events == [
        "started",
        "execution_failed",
        "completed",
    ]


@pytest.mark.asyncio
async def test_run_handles_invalid_tool_arguments(
    context: dict,
    queue: FakeQueue,
) -> None:
    llm_client = FakeLLMClient(
        completion(
            tool_calls=[
                tool_call(arguments="invalid json"),
            ],
        ),
        completion("Intermediate response"),
        completion('{"summary": "Done"}'),
    )

    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
        tools=[FakeTool()],
    )

    result = await agent.run(context)

    tool_result = json.loads(result["messages"][3]["content"])

    assert tool_result["error_type"] == "JSONDecodeError"

    events = [call.args[0]["data"]["event"] for call in queue.put.await_args_list]
    assert "execution_failed" in events


@pytest.mark.asyncio
async def test_run_rejects_non_object_tool_arguments(
    context: dict,
    queue: FakeQueue,
) -> None:
    llm_client = FakeLLMClient(
        completion(
            tool_calls=[
                tool_call(arguments="[1, 2, 3]"),
            ],
        ),
        completion("Intermediate response"),
        completion('{"summary": "Done"}'),
    )

    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
        tools=[FakeTool()],
    )

    result = await agent.run(context)

    tool_result = json.loads(result["messages"][3]["content"])

    assert tool_result == {
        "error_type": "ValueError",
        "error": "Tool arguments must be a JSON object.",
    }


@pytest.mark.asyncio
async def test_run_handles_guardrail_error(
    context: dict,
    queue: FakeQueue,
) -> None:
    tool = FakeTool()
    guardrail = FakeGuardrail(ValueError("Blocked by guardrail"))

    llm_client = FakeLLMClient(
        completion(
            tool_calls=[tool_call()],
        ),
        completion("Intermediate response"),
        completion('{"summary": "Done"}'),
    )

    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
        tools=[tool],
        guardrails=[guardrail],
    )

    result = await agent.run(context)

    tool_result = json.loads(result["messages"][3]["content"])

    assert tool_result == {
        "error_type": "ValueError",
        "error": "Blocked by guardrail",
    }

    tool.execute.assert_not_awaited()


@pytest.mark.asyncio
async def test_run_handles_tool_execution_error(
    context: dict,
    queue: FakeQueue,
) -> None:
    tool = FakeTool()
    tool.execute.side_effect = RuntimeError("Tool failed")

    llm_client = FakeLLMClient(
        completion(
            tool_calls=[tool_call()],
        ),
        completion("Intermediate response"),
        completion('{"summary": "Done"}'),
    )

    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
        tools=[tool],
    )

    result = await agent.run(context)

    tool_result = json.loads(result["messages"][3]["content"])

    assert tool_result == {
        "error_type": "RuntimeError",
        "error": "Tool failed",
    }


@pytest.mark.asyncio
async def test_run_records_usage_metrics(
    context: dict,
    queue: FakeQueue,
) -> None:
    llm_client = FakeLLMClient(
        completion(
            "Intermediate response",
            prompt_tokens=100,
            completion_tokens=20,
        ),
        completion(
            '{"summary": "Done"}',
            prompt_tokens=200,
            completion_tokens=30,
        ),
    )

    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
    )

    result = await agent.run(context)

    assert len(result["metrics"]) == 2

    assert result["metrics"][0]["request_tokens"] == 100
    assert result["metrics"][0]["response_tokens"] == 20

    assert result["metrics"][1]["request_tokens"] == 200
    assert result["metrics"][1]["response_tokens"] == 30

    assert result["metrics"][0]["duration_sec"] >= 0
    assert result["metrics"][1]["duration_sec"] >= 0


@pytest.mark.asyncio
async def test_run_handles_missing_usage(
    context: dict,
    queue: FakeQueue,
) -> None:
    first = completion("Intermediate response")
    second = completion('{"summary": "Done"}')
    first.pop("usage")
    second.pop("usage")

    llm_client = FakeLLMClient(first, second)

    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
    )

    result = await agent.run(context)

    for metric in result["metrics"]:
        assert metric["request_tokens"] == 0
        assert metric["response_tokens"] == 0


@pytest.mark.asyncio
async def test_run_logs_llm_request_error(
    context: dict,
    queue: FakeQueue,
) -> None:
    llm_client = FakeLLMClient()
    llm_client.create.side_effect = RuntimeError("LLM unavailable")

    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
    )

    with pytest.raises(RuntimeError, match="LLM unavailable"):
        await agent.run(context)

    assert queue.put.await_count == 2

    error_log = queue.put.await_args_list[1].args[0]

    assert error_log["type"] == "log"
    assert error_log["data"]["level"] == "error"
    assert error_log["data"]["source"] == "llm"
    assert error_log["data"]["event"] == "request_failed"
    assert error_log["data"]["details"]["iteration"] == 1
    assert error_log["data"]["details"]["error_type"] == "RuntimeError"


@pytest.mark.asyncio
async def test_run_logs_final_llm_request_error(
    context: dict,
    queue: FakeQueue,
) -> None:
    llm_client = FakeLLMClient(
        completion("Intermediate response"),
    )
    llm_client.create.side_effect = [
        completion("Intermediate response"),
        RuntimeError("Final request failed"),
    ]

    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
    )

    with pytest.raises(RuntimeError, match="Final request failed"):
        await agent.run(context)

    error_log = queue.put.await_args_list[1].args[0]

    assert error_log["data"]["source"] == "llm"
    assert error_log["data"]["event"] == "final_request_failed"
    assert error_log["data"]["details"]["error"] == "Final request failed"


@pytest.mark.asyncio
async def test_run_logs_response_parser_error(
    context: dict,
    queue: FakeQueue,
) -> None:
    parser = FakeResponseParser()
    parser.parse.side_effect = ValueError("Invalid response")

    llm_client = FakeLLMClient(
        completion("Intermediate response"),
    )

    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
        response_parsers=[parser],
    )

    with pytest.raises(ValueError, match="Invalid response"):
        await agent.run(context)

    error_log = queue.put.await_args_list[1].args[0]

    assert error_log["data"]["source"] == "agent"
    assert error_log["data"]["event"] == "response_parsing_failed"
    assert error_log["data"]["details"]["iteration"] == 1


@pytest.mark.asyncio
async def test_run_logs_final_response_parser_error(
    context: dict,
    queue: FakeQueue,
) -> None:
    parser = FakeResponseParser()

    def parse_response(response: dict) -> dict:
        if response["content"] == "Intermediate response":
            return response

        raise ValueError("Invalid final response")

    parser.parse.side_effect = parse_response

    llm_client = FakeLLMClient(
        completion("Intermediate response"),
        completion('{"summary": "Done"}'),
    )

    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
        response_parsers=[parser],
    )

    with pytest.raises(ValueError, match="Invalid final response"):
        await agent.run(context)

    assert parser.parse.call_count == 2

    error_log = queue.put.await_args_list[1].args[0]

    assert error_log["data"]["source"] == "agent"
    assert error_log["data"]["event"] == "final_response_parsing_failed"
    assert error_log["data"]["details"]["error"] == "Invalid final response"


@pytest.mark.asyncio
async def test_run_logs_invalid_final_json(
    context: dict,
    queue: FakeQueue,
) -> None:
    llm_client = FakeLLMClient(
        completion("Intermediate response"),
        completion("not valid json"),
    )

    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
    )

    with pytest.raises(json.JSONDecodeError):
        await agent.run(context)

    error_log = queue.put.await_args_list[1].args[0]

    assert error_log["data"]["event"] == "final_response_parsing_failed"


@pytest.mark.asyncio
async def test_run_reraises_cancellation_during_llm_request(
    context: dict,
    queue: FakeQueue,
) -> None:
    llm_client = FakeLLMClient()
    llm_client.create.side_effect = asyncio.CancelledError

    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
    )

    with pytest.raises(asyncio.CancelledError):
        await agent.run(context)

    assert queue.put.await_count == 1


@pytest.mark.asyncio
async def test_run_reraises_cancellation_during_tool_execution(
    context: dict,
    queue: FakeQueue,
) -> None:
    tool = FakeTool()
    tool.execute.side_effect = asyncio.CancelledError

    llm_client = FakeLLMClient(
        completion(
            tool_calls=[tool_call()],
        ),
    )

    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
        tools=[tool],
    )

    with pytest.raises(asyncio.CancelledError):
        await agent.run(context)

    assert queue.put.await_count == 1


@pytest.mark.asyncio
async def test_run_logs_started_and_completed_with_same_trace_id(
    context: dict,
    queue: FakeQueue,
) -> None:
    llm_client = FakeLLMClient(
        completion("Intermediate response"),
        completion('{"summary": "Done"}'),
    )

    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
    )

    await agent.run(context)

    started = queue.put.await_args_list[0].args[0]["data"]
    completed = queue.put.await_args_list[-1].args[0]["data"]

    assert started["event"] == "started"
    assert completed["event"] == "completed"

    assert started["trace_id"] == completed["trace_id"]
    assert started["sequence"] == 1
    assert completed["sequence"] == 2

    assert started["details"]["model"] == "test-model"
    assert completed["details"]["iterations"] == 1
    assert len(completed["details"]["metrics"]) == 2


@pytest.mark.asyncio
async def test_run_returns_final_messages_and_metrics(
    context: dict,
    queue: FakeQueue,
) -> None:
    llm_client = FakeLLMClient(
        completion("Intermediate response"),
        completion('{"summary": "Done"}'),
    )

    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
    )

    result = await agent.run(context)

    assert set(result) == {
        "final",
        "messages",
        "metrics",
    }
    assert result["final"] == {"summary": "Done"}
    assert isinstance(result["messages"], list)
    assert isinstance(result["metrics"], list)
