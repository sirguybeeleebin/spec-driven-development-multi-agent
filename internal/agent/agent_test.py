from __future__ import annotations

import asyncio
import json
from collections.abc import Callable

import pytest

from internal.agent.agent import Agent
from internal.models import MetricNames, Roles


class ExampleQueue:
    def __init__(self) -> None:
        self.items: list[dict] = []

    async def put(self, item: dict) -> None:
        self.items.append(item)


class ExampleLLMClient:
    def __init__(
        self,
        completions: list[dict | BaseException],
        model: str = "test-model",
    ) -> None:
        self.completions = completions
        self.model = model
        self.calls: list[dict] = []

    async def create(
        self,
        *,
        messages: list[dict],
        tools: list[dict] | None = None,
    ) -> dict:
        self.calls.append(
            {
                "messages": messages,
                "tools": tools,
            },
        )

        if not self.completions:
            raise AssertionError("No LLM completion configured")

        completion = self.completions.pop(0)

        if isinstance(completion, BaseException):
            raise completion

        return completion


class ExamplePromptProvider:
    def __init__(
        self,
        system: str = "System prompt",
        final_user: str = "Return the final JSON response",
        user: str = "User prompt",
        final: dict | None = None,
        parse_error: Exception | None = None,
    ) -> None:
        self._system = system
        self._final_user = final_user
        self.user = user
        self.final = final or {"result": "success"}
        self.parse_error = parse_error
        self.formatted_context: dict | None = None
        self.formatted_skills: list[dict] | None = None
        self.parsed_response: str | None = None

    @property
    def system(self) -> str:
        return self._system

    @property
    def final_user(self) -> str:
        return self._final_user

    def format_user(
        self,
        context: dict,
        skills: list[dict],
    ) -> str:
        self.formatted_context = context
        self.formatted_skills = skills
        return self.user

    def parse_final_response(self, response: str) -> dict:
        self.parsed_response = response

        if self.parse_error is not None:
            raise self.parse_error

        return self.final


class ExampleSkillRepository:
    def __init__(self, skills: list[dict] | None = None) -> None:
        self.skills = skills or []
        self.list_calls = 0

    async def list(self) -> list[dict]:
        self.list_calls += 1
        return self.skills


class ExampleTool:
    def __init__(
        self,
        name: str = "example",
        result: dict | None = None,
        error: BaseException | None = None,
        schema: dict | None = None,
    ) -> None:
        self._name = name
        self.result = result or {"result": "tool success"}
        self.error = error
        self.schema = schema or {
            "type": "function",
            "function": {
                "name": name,
                "description": "Example tool",
                "parameters": {
                    "type": "object",
                    "properties": {},
                },
            },
        }
        self.executed_args: list[dict] = []

    @property
    def name(self) -> str:
        return self._name

    def get_openai_schema(self) -> dict:
        return self.schema

    async def execute(self, args: dict) -> dict:
        self.executed_args.append(args)

        if self.error is not None:
            raise self.error

        return self.result


class ExampleGuardrail:
    def __init__(self, error: Exception | None = None) -> None:
        self.error = error
        self.checked: list[dict] = []

    def check(self, tool_call: dict) -> None:
        self.checked.append(tool_call)

        if self.error is not None:
            raise self.error


class ExampleResponseParser:
    def __init__(
        self,
        error: Exception | None = None,
        transform: Callable[[dict], dict] | None = None,
    ) -> None:
        self.error = error
        self.transform = transform
        self.parsed: list[dict] = []

    def parse(self, response: dict) -> dict:
        self.parsed.append(response)

        if self.error is not None:
            raise self.error

        if self.transform is not None:
            return self.transform(response)

        return response


def make_completion(
    content: str | None = "Assistant response",
    *,
    tool_calls: list[dict] | None = None,
    usage: dict | None = None,
    role: str = "assistant",
) -> dict:
    message = {
        "role": role,
        "content": content,
    }

    if tool_calls is not None:
        message["tool_calls"] = tool_calls

    return {
        "choices": [
            {
                "message": message,
            },
        ],
        "usage": usage
        or {
            "prompt_tokens": 10,
            "completion_tokens": 5,
        },
    }


def make_tool_call(
    name: str = "example",
    arguments: str = '{"value": "test"}',
    tool_call_id: str = "call-1",
) -> dict:
    return {
        "id": tool_call_id,
        "type": "function",
        "function": {
            "name": name,
            "arguments": arguments,
        },
    }


def get_tool_messages(messages: list[dict]) -> list[dict]:
    return [message for message in messages if message["role"] == Roles.TOOL]


@pytest.fixture
def queue() -> ExampleQueue:
    return ExampleQueue()


@pytest.fixture
def prompt_provider() -> ExamplePromptProvider:
    return ExamplePromptProvider()


@pytest.fixture
def skill_repository() -> ExampleSkillRepository:
    return ExampleSkillRepository(
        [
            {
                "name": "example-skill",
                "description": "Example skill",
            },
        ],
    )


def create_agent(
    *,
    llm_client: ExampleLLMClient,
    queue: ExampleQueue,
    prompt_provider: ExamplePromptProvider | None = None,
    skill_repository: ExampleSkillRepository | None = None,
    tools: list[ExampleTool] | None = None,
    guardrails: list[ExampleGuardrail] | None = None,
    response_parsers: list[ExampleResponseParser] | None = None,
    num_iterations: int = 3,
) -> Agent:
    return Agent(
        llm_client=llm_client,
        queue=queue,
        prompt_provider=prompt_provider or ExamplePromptProvider(),
        skill_repository=skill_repository or ExampleSkillRepository(),
        tools=tools or [],
        guardrails=guardrails or [],
        response_parsers=response_parsers or [],
        num_iterations=num_iterations,
    )


@pytest.mark.asyncio
async def test_run_returns_final_response(
    queue: ExampleQueue,
) -> None:
    llm_client = ExampleLLMClient(
        [
            make_completion(content="Intermediate response"),
            make_completion(content='{"result": "success"}'),
        ],
    )
    prompt_provider = ExamplePromptProvider(
        final={"result": "success"},
    )
    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
        prompt_provider=prompt_provider,
    )

    result = await agent.run({"task": "example"})

    assert result["final"] == {"result": "success"}
    assert len(result["messages"]) == 5
    assert len(result["metrics"]) == 2


@pytest.mark.asyncio
async def test_run_builds_initial_messages(
    queue: ExampleQueue,
) -> None:
    llm_client = ExampleLLMClient(
        [
            make_completion(),
            make_completion(content='{"result": "success"}'),
        ],
    )
    prompt_provider = ExamplePromptProvider(
        system="Test system",
        user="Formatted user prompt",
        final_user="Final prompt",
    )
    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
        prompt_provider=prompt_provider,
    )

    await agent.run({"task": "example"})

    initial_messages = llm_client.calls[0]["messages"]

    assert initial_messages[0] == {
        "role": Roles.SYSTEM,
        "content": "Test system",
    }
    assert initial_messages[1] == {
        "role": Roles.USER,
        "content": "Formatted user prompt",
    }

    assert llm_client.calls[1]["messages"][-1] == {
        "role": Roles.USER,
        "content": "Final prompt",
    }


@pytest.mark.asyncio
async def test_run_loads_skills_and_formats_user_prompt(
    queue: ExampleQueue,
    skill_repository: ExampleSkillRepository,
) -> None:
    llm_client = ExampleLLMClient(
        [
            make_completion(),
            make_completion(content='{"result": "success"}'),
        ],
    )
    prompt_provider = ExamplePromptProvider()
    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
        prompt_provider=prompt_provider,
        skill_repository=skill_repository,
    )
    context = {"task": "example"}

    await agent.run(context)

    assert skill_repository.list_calls == 1
    assert prompt_provider.formatted_context is context
    assert prompt_provider.formatted_skills == skill_repository.skills


@pytest.mark.asyncio
async def test_run_passes_tool_schemas_to_llm(
    queue: ExampleQueue,
) -> None:
    tool = ExampleTool()
    llm_client = ExampleLLMClient(
        [
            make_completion(),
            make_completion(content='{"result": "success"}'),
        ],
    )
    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
        tools=[tool],
    )

    await agent.run({})

    assert llm_client.calls[0]["tools"] == [tool.schema]
    assert llm_client.calls[1]["tools"] == [tool.schema]


@pytest.mark.asyncio
async def test_run_passes_none_when_there_are_no_tools(
    queue: ExampleQueue,
) -> None:
    llm_client = ExampleLLMClient(
        [
            make_completion(),
            make_completion(content='{"result": "success"}'),
        ],
    )
    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
    )

    await agent.run({})

    assert llm_client.calls[0]["tools"] is None
    assert llm_client.calls[1]["tools"] is None


@pytest.mark.asyncio
async def test_run_executes_tool_call(
    queue: ExampleQueue,
) -> None:
    tool = ExampleTool(
        result={"value": "executed"},
    )
    tool_call = make_tool_call(
        arguments='{"value": "input"}',
    )
    llm_client = ExampleLLMClient(
        [
            make_completion(tool_calls=[tool_call]),
            make_completion(),
            make_completion(content='{"result": "success"}'),
        ],
    )
    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
        tools=[tool],
    )

    result = await agent.run({})

    assert tool.executed_args == [{"value": "input"}]
    assert result["messages"][3] == {
        "role": Roles.TOOL,
        "tool_call_id": "call-1",
        "content": json.dumps(
            {"value": "executed"},
            ensure_ascii=False,
            default=str,
        ),
    }


@pytest.mark.asyncio
async def test_run_executes_multiple_tool_calls(
    queue: ExampleQueue,
) -> None:
    first_tool = ExampleTool(
        name="first",
        result={"result": "first"},
    )
    second_tool = ExampleTool(
        name="second",
        result={"result": "second"},
    )
    tool_calls = [
        make_tool_call(
            name="first",
            arguments='{"value": 1}',
            tool_call_id="call-1",
        ),
        make_tool_call(
            name="second",
            arguments='{"value": 2}',
            tool_call_id="call-2",
        ),
    ]
    llm_client = ExampleLLMClient(
        [
            make_completion(tool_calls=tool_calls),
            make_completion(),
            make_completion(content='{"result": "success"}'),
        ],
    )
    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
        tools=[first_tool, second_tool],
    )

    result = await agent.run({})

    assert first_tool.executed_args == [{"value": 1}]
    assert second_tool.executed_args == [{"value": 2}]

    tool_messages = get_tool_messages(result["messages"])

    assert len(tool_messages) == 2
    assert tool_messages[0]["tool_call_id"] == "call-1"
    assert tool_messages[1]["tool_call_id"] == "call-2"


@pytest.mark.asyncio
async def test_run_executes_guardrails_before_tool(
    queue: ExampleQueue,
) -> None:
    tool = ExampleTool()
    guardrail = ExampleGuardrail()
    tool_call = make_tool_call()

    llm_client = ExampleLLMClient(
        [
            make_completion(tool_calls=[tool_call]),
            make_completion(),
            make_completion(content='{"result": "success"}'),
        ],
    )
    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
        tools=[tool],
        guardrails=[guardrail],
    )

    await agent.run({})

    assert guardrail.checked == [tool_call]
    assert tool.executed_args == [{"value": "test"}]


@pytest.mark.asyncio
async def test_run_executes_all_guardrails(
    queue: ExampleQueue,
) -> None:
    tool = ExampleTool()
    first_guardrail = ExampleGuardrail()
    second_guardrail = ExampleGuardrail()
    tool_call = make_tool_call()

    llm_client = ExampleLLMClient(
        [
            make_completion(tool_calls=[tool_call]),
            make_completion(),
            make_completion(content='{"result": "success"}'),
        ],
    )
    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
        tools=[tool],
        guardrails=[first_guardrail, second_guardrail],
    )

    await agent.run({})

    assert first_guardrail.checked == [tool_call]
    assert second_guardrail.checked == [tool_call]


@pytest.mark.asyncio
async def test_run_parses_each_llm_response(
    queue: ExampleQueue,
) -> None:
    parser = ExampleResponseParser()
    llm_client = ExampleLLMClient(
        [
            make_completion(),
            make_completion(content='{"result": "success"}'),
        ],
    )
    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
        response_parsers=[parser],
    )

    await agent.run({})

    assert len(parser.parsed) == 2


@pytest.mark.asyncio
async def test_run_applies_response_parsers_in_order(
    queue: ExampleQueue,
) -> None:
    first_parser = ExampleResponseParser(
        transform=lambda response: {
            **response,
            "content": f"{response['content']} first",
        },
    )
    second_parser = ExampleResponseParser(
        transform=lambda response: {
            **response,
            "content": f"{response['content']} second",
        },
    )
    llm_client = ExampleLLMClient(
        [
            make_completion(content="intermediate"),
            make_completion(content='{"result": "success"}'),
        ],
    )
    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
        response_parsers=[first_parser, second_parser],
    )

    await agent.run({})

    assert first_parser.parsed[0]["content"] == "intermediate"
    assert second_parser.parsed[0]["content"] == "intermediate first"


@pytest.mark.asyncio
async def test_run_stops_iteration_when_response_has_no_tool_calls(
    queue: ExampleQueue,
) -> None:
    llm_client = ExampleLLMClient(
        [
            make_completion(),
            make_completion(content='{"result": "success"}'),
        ],
    )
    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
        num_iterations=5,
    )

    await agent.run({})

    assert len(llm_client.calls) == 2


@pytest.mark.asyncio
async def test_run_respects_maximum_iterations(
    queue: ExampleQueue,
) -> None:
    tool = ExampleTool()
    llm_client = ExampleLLMClient(
        [
            make_completion(
                tool_calls=[
                    make_tool_call(
                        tool_call_id=f"call-{index}",
                    ),
                ],
            )
            for index in range(3)
        ]
        + [
            make_completion(content='{"result": "success"}'),
        ],
    )
    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
        tools=[tool],
        num_iterations=3,
    )

    result = await agent.run({})

    assert len(llm_client.calls) == 4
    assert len(tool.executed_args) == 3
    assert result["final"] == {"result": "success"}


@pytest.mark.asyncio
async def test_run_handles_unknown_tool(
    queue: ExampleQueue,
) -> None:
    tool_call = make_tool_call(name="unknown")
    llm_client = ExampleLLMClient(
        [
            make_completion(tool_calls=[tool_call]),
            make_completion(),
            make_completion(content='{"result": "success"}'),
        ],
    )
    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
    )

    result = await agent.run({})

    tool_message = get_tool_messages(result["messages"])[0]
    tool_result = json.loads(tool_message["content"])

    assert tool_result == {
        "error_type": "ValueError",
        "error": "Unknown tool: unknown",
    }


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "arguments",
    [
        "invalid json",
        "[]",
        "null",
        '"string"',
        "123",
        "true",
    ],
)
async def test_run_handles_invalid_tool_arguments(
    queue: ExampleQueue,
    arguments: str,
) -> None:
    tool = ExampleTool()
    tool_call = make_tool_call(arguments=arguments)
    llm_client = ExampleLLMClient(
        [
            make_completion(tool_calls=[tool_call]),
            make_completion(),
            make_completion(content='{"result": "success"}'),
        ],
    )
    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
        tools=[tool],
    )

    result = await agent.run({})

    tool_message = get_tool_messages(result["messages"])[0]
    tool_result = json.loads(tool_message["content"])

    expected_error_type = "JSONDecodeError" if arguments == "invalid json" else "ValueError"

    assert tool_result["error_type"] == expected_error_type


@pytest.mark.asyncio
async def test_run_handles_tool_execution_error(
    queue: ExampleQueue,
) -> None:
    tool = ExampleTool(
        error=RuntimeError("Tool failed"),
    )
    tool_call = make_tool_call()
    llm_client = ExampleLLMClient(
        [
            make_completion(tool_calls=[tool_call]),
            make_completion(),
            make_completion(content='{"result": "success"}'),
        ],
    )
    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
        tools=[tool],
    )

    result = await agent.run({})

    tool_message = get_tool_messages(result["messages"])[0]
    tool_result = json.loads(tool_message["content"])

    assert tool_result == {
        "error_type": "RuntimeError",
        "error": "Tool failed",
    }


@pytest.mark.asyncio
async def test_run_handles_guardrail_error(
    queue: ExampleQueue,
) -> None:
    tool = ExampleTool()
    guardrail = ExampleGuardrail(
        error=ValueError("Operation rejected"),
    )
    tool_call = make_tool_call()
    llm_client = ExampleLLMClient(
        [
            make_completion(tool_calls=[tool_call]),
            make_completion(),
            make_completion(content='{"result": "success"}'),
        ],
    )
    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
        tools=[tool],
        guardrails=[guardrail],
    )

    result = await agent.run({})

    tool_message = get_tool_messages(result["messages"])[0]
    tool_result = json.loads(tool_message["content"])

    assert tool_result == {
        "error_type": "ValueError",
        "error": "Operation rejected",
    }
    assert tool.executed_args == []


@pytest.mark.asyncio
async def test_run_logs_tool_execution_error(
    queue: ExampleQueue,
) -> None:
    tool = ExampleTool(
        error=RuntimeError("Tool failed"),
    )
    tool_call = make_tool_call()
    llm_client = ExampleLLMClient(
        [
            make_completion(tool_calls=[tool_call]),
            make_completion(),
            make_completion(content='{"result": "success"}'),
        ],
    )
    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
        tools=[tool],
    )

    await agent.run({})

    error_logs = [item for item in queue.items if item["data"]["event"] == "execution_failed"]

    assert len(error_logs) == 1

    details = error_logs[0]["data"]["details"]

    assert details["id"] == "call-1"
    assert details["name"] == "example"
    assert details["arguments"] == {"value": "test"}
    assert details["error_type"] == "RuntimeError"
    assert details["error"] == "Tool failed"


@pytest.mark.asyncio
async def test_run_logs_invalid_tool_arguments(
    queue: ExampleQueue,
) -> None:
    tool_call = make_tool_call(arguments="invalid json")
    llm_client = ExampleLLMClient(
        [
            make_completion(tool_calls=[tool_call]),
            make_completion(),
            make_completion(content='{"result": "success"}'),
        ],
    )
    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
    )

    await agent.run({})

    error_logs = [item for item in queue.items if item["data"]["event"] == "execution_failed"]

    assert len(error_logs) == 1
    assert error_logs[0]["data"]["details"]["arguments"] == "invalid json"
    assert error_logs[0]["data"]["details"]["error_type"] == "JSONDecodeError"


@pytest.mark.asyncio
async def test_run_logs_started_and_completed_events(
    queue: ExampleQueue,
) -> None:
    llm_client = ExampleLLMClient(
        [
            make_completion(),
            make_completion(content='{"result": "success"}'),
        ],
    )
    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
    )

    await agent.run({})

    events = [item["data"]["event"] for item in queue.items]

    assert events == ["started", "completed"]


@pytest.mark.asyncio
async def test_run_logs_started_event_with_model(
    queue: ExampleQueue,
) -> None:
    llm_client = ExampleLLMClient(
        [
            make_completion(),
            make_completion(content='{"result": "success"}'),
        ],
        model="custom-model",
    )
    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
    )

    await agent.run({})

    started = queue.items[0]

    assert started["type"] == "log"
    assert started["data"]["level"] == "info"
    assert started["data"]["source"] == "agent"
    assert started["data"]["event"] == "started"
    assert started["data"]["message"] == "Agent started"
    assert started["data"]["details"]["model"] == "custom-model"
    assert started["data"]["sequence"] == 1
    assert started["data"]["elapsed_sec"] == 0


@pytest.mark.asyncio
async def test_run_logs_completed_metrics(
    queue: ExampleQueue,
) -> None:
    llm_client = ExampleLLMClient(
        [
            make_completion(
                usage={
                    "prompt_tokens": 20,
                    "completion_tokens": 10,
                },
            ),
            make_completion(
                content='{"result": "success"}',
                usage={
                    "prompt_tokens": 30,
                    "completion_tokens": 15,
                },
            ),
        ],
    )
    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
    )

    result = await agent.run({})

    completed = queue.items[-1]

    assert completed["data"]["event"] == "completed"
    assert completed["data"]["level"] == "info"
    assert completed["data"]["source"] == "agent"
    assert completed["data"]["message"] == "Agent completed"
    assert completed["data"]["details"]["iterations"] == 1
    assert completed["data"]["details"]["metrics"] == result["metrics"]

    assert len(result["metrics"]) == 2

    first_metric = result["metrics"][0]
    final_metric = result["metrics"][1]

    assert first_metric[MetricNames.REQUEST_TOKENS] == 20
    assert first_metric[MetricNames.RESPONSE_TOKENS] == 10
    assert first_metric[MetricNames.DURATION_SEC] >= 0

    assert final_metric[MetricNames.REQUEST_TOKENS] == 30
    assert final_metric[MetricNames.RESPONSE_TOKENS] == 15
    assert final_metric[MetricNames.DURATION_SEC] >= 0


@pytest.mark.asyncio
async def test_run_uses_zero_token_counts_when_usage_is_missing(
    queue: ExampleQueue,
) -> None:
    llm_client = ExampleLLMClient(
        [
            {
                "choices": [
                    {
                        "message": {
                            "role": "assistant",
                            "content": "Intermediate",
                        },
                    },
                ],
            },
            {
                "choices": [
                    {
                        "message": {
                            "role": "assistant",
                            "content": '{"result": "success"}',
                        },
                    },
                ],
            },
        ],
    )
    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
    )

    result = await agent.run({})

    for metric in result["metrics"]:
        assert metric[MetricNames.REQUEST_TOKENS] == 0
        assert metric[MetricNames.RESPONSE_TOKENS] == 0


@pytest.mark.asyncio
async def test_run_logs_llm_request_error(
    queue: ExampleQueue,
) -> None:
    llm_client = ExampleLLMClient(
        [
            RuntimeError("LLM unavailable"),
        ],
    )
    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
    )

    with pytest.raises(RuntimeError, match="LLM unavailable"):
        await agent.run({})

    error_logs = [item for item in queue.items if item["data"]["event"] == "request_failed"]

    assert len(error_logs) == 1

    error_log = error_logs[0]["data"]

    assert error_log["level"] == "error"
    assert error_log["source"] == "llm"
    assert error_log["message"] == "LLM request failed"
    assert error_log["details"]["iteration"] == 1
    assert error_log["details"]["error_type"] == "RuntimeError"
    assert error_log["details"]["error"] == "LLM unavailable"


@pytest.mark.asyncio
async def test_run_logs_llm_error_on_second_iteration(
    queue: ExampleQueue,
) -> None:
    tool_call = make_tool_call()
    llm_client = ExampleLLMClient(
        [
            make_completion(tool_calls=[tool_call]),
            RuntimeError("Second request failed"),
        ],
    )
    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
        tools=[ExampleTool()],
    )

    with pytest.raises(RuntimeError, match="Second request failed"):
        await agent.run({})

    error_log = queue.items[-1]["data"]

    assert error_log["event"] == "request_failed"
    assert error_log["details"]["iteration"] == 2


@pytest.mark.asyncio
async def test_run_logs_final_llm_request_error(
    queue: ExampleQueue,
) -> None:
    llm_client = ExampleLLMClient(
        [
            make_completion(),
            RuntimeError("Final request failed"),
        ],
    )
    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
    )

    with pytest.raises(RuntimeError, match="Final request failed"):
        await agent.run({})

    error_logs = [item for item in queue.items if item["data"]["event"] == "final_request_failed"]

    assert len(error_logs) == 1

    error_log = error_logs[0]["data"]

    assert error_log["level"] == "error"
    assert error_log["source"] == "llm"
    assert error_log["message"] == "Final LLM request failed"
    assert error_log["details"]["error_type"] == "RuntimeError"
    assert error_log["details"]["error"] == "Final request failed"


@pytest.mark.asyncio
async def test_run_logs_response_parsing_error(
    queue: ExampleQueue,
) -> None:
    parser = ExampleResponseParser(
        error=ValueError("Cannot parse response"),
    )
    llm_client = ExampleLLMClient(
        [
            make_completion(),
        ],
    )
    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
        response_parsers=[parser],
    )

    with pytest.raises(ValueError, match="Cannot parse response"):
        await agent.run({})

    error_log = queue.items[-1]["data"]

    assert error_log["event"] == "response_parsing_failed"
    assert error_log["source"] == "agent"
    assert error_log["details"]["iteration"] == 1
    assert error_log["details"]["error_type"] == "ValueError"


@pytest.mark.asyncio
async def test_run_logs_final_response_parsing_error(
    queue: ExampleQueue,
) -> None:
    prompt_provider = ExamplePromptProvider(
        parse_error=ValueError("Invalid final response"),
    )
    llm_client = ExampleLLMClient(
        [
            make_completion(),
            make_completion(content="not valid final response"),
        ],
    )
    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
        prompt_provider=prompt_provider,
    )

    with pytest.raises(ValueError, match="Invalid final response"):
        await agent.run({})

    error_log = queue.items[-1]["data"]

    assert error_log["event"] == "final_response_parsing_failed"
    assert error_log["source"] == "agent"
    assert error_log["details"]["error_type"] == "ValueError"
    assert error_log["details"]["error"] == "Invalid final response"


@pytest.mark.asyncio
async def test_run_passes_final_response_content_to_prompt_provider(
    queue: ExampleQueue,
) -> None:
    prompt_provider = ExamplePromptProvider()
    llm_client = ExampleLLMClient(
        [
            make_completion(),
            make_completion(content='{"answer": 42}'),
        ],
    )
    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
        prompt_provider=prompt_provider,
    )

    await agent.run({})

    assert prompt_provider.parsed_response == '{"answer": 42}'


@pytest.mark.asyncio
async def test_run_preserves_unicode_in_tool_result(
    queue: ExampleQueue,
) -> None:
    tool = ExampleTool(
        result={"message": "Привет, мир!"},
    )
    llm_client = ExampleLLMClient(
        [
            make_completion(
                tool_calls=[make_tool_call()],
            ),
            make_completion(),
            make_completion(content='{"result": "success"}'),
        ],
    )
    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
        tools=[tool],
    )

    result = await agent.run({})

    tool_message = get_tool_messages(result["messages"])[0]

    assert tool_message["content"] == '{"message": "Привет, мир!"}'


@pytest.mark.asyncio
async def test_run_serializes_non_json_tool_result_values(
    queue: ExampleQueue,
) -> None:
    tool = ExampleTool(
        result={"value": object()},
    )
    llm_client = ExampleLLMClient(
        [
            make_completion(
                tool_calls=[make_tool_call()],
            ),
            make_completion(),
            make_completion(content='{"result": "success"}'),
        ],
    )
    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
        tools=[tool],
    )

    result = await agent.run({})

    tool_message = get_tool_messages(result["messages"])[0]
    parsed_content = json.loads(tool_message["content"])

    assert isinstance(parsed_content["value"], str)


@pytest.mark.asyncio
async def test_run_re_raises_cancellation_during_llm_request(
    queue: ExampleQueue,
) -> None:
    llm_client = ExampleLLMClient(
        [
            asyncio.CancelledError(),
        ],
    )
    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
    )

    with pytest.raises(asyncio.CancelledError):
        await agent.run({})

    events = [item["data"]["event"] for item in queue.items]

    assert events == ["started"]


@pytest.mark.asyncio
async def test_run_re_raises_cancellation_during_tool_execution(
    queue: ExampleQueue,
) -> None:
    tool = ExampleTool(
        error=asyncio.CancelledError(),
    )
    llm_client = ExampleLLMClient(
        [
            make_completion(
                tool_calls=[make_tool_call()],
            ),
        ],
    )
    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
        tools=[tool],
    )

    with pytest.raises(asyncio.CancelledError):
        await agent.run({})

    events = [item["data"]["event"] for item in queue.items]

    assert events == ["started"]


@pytest.mark.asyncio
async def test_run_re_raises_cancellation_during_final_request(
    queue: ExampleQueue,
) -> None:
    llm_client = ExampleLLMClient(
        [
            make_completion(),
            asyncio.CancelledError(),
        ],
    )
    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
    )

    with pytest.raises(asyncio.CancelledError):
        await agent.run({})

    events = [item["data"]["event"] for item in queue.items]

    assert events == ["started"]


@pytest.mark.asyncio
async def test_run_assigns_sequence_numbers_to_logs(
    queue: ExampleQueue,
) -> None:
    tool = ExampleTool(
        error=RuntimeError("Tool failed"),
    )
    llm_client = ExampleLLMClient(
        [
            make_completion(
                tool_calls=[make_tool_call()],
            ),
            make_completion(),
            make_completion(content='{"result": "success"}'),
        ],
    )
    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
        tools=[tool],
    )

    await agent.run({})

    sequences = [item["data"]["sequence"] for item in queue.items]

    assert sequences == [1, 2, 3]


@pytest.mark.asyncio
async def test_run_uses_same_trace_id_for_all_logs(
    queue: ExampleQueue,
) -> None:
    tool = ExampleTool(
        error=RuntimeError("Tool failed"),
    )
    llm_client = ExampleLLMClient(
        [
            make_completion(
                tool_calls=[make_tool_call()],
            ),
            make_completion(),
            make_completion(content='{"result": "success"}'),
        ],
    )
    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
        tools=[tool],
    )

    await agent.run({})

    trace_ids = {item["data"]["trace_id"] for item in queue.items}

    assert len(trace_ids) == 1
    assert next(iter(trace_ids))


@pytest.mark.asyncio
async def test_run_converts_response_role_to_enum(
    queue: ExampleQueue,
) -> None:
    llm_client = ExampleLLMClient(
        [
            make_completion(role="assistant"),
            make_completion(
                content='{"result": "success"}',
                role="assistant",
            ),
        ],
    )
    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
    )

    result = await agent.run({})

    assert result["messages"][2]["role"] == Roles.ASSISTANT
    assert result["messages"][-1]["role"] == Roles.ASSISTANT


@pytest.mark.asyncio
async def test_run_normalizes_none_response_content(
    queue: ExampleQueue,
) -> None:
    llm_client = ExampleLLMClient(
        [
            make_completion(content=None),
            make_completion(content=None),
        ],
    )
    prompt_provider = ExamplePromptProvider()
    agent = create_agent(
        llm_client=llm_client,
        queue=queue,
        prompt_provider=prompt_provider,
    )

    await agent.run({})

    assert llm_client.calls[0]["messages"][-1]["content"] == "User prompt"
    assert prompt_provider.parsed_response == ""
