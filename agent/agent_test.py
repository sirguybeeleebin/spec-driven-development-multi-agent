import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from agent.agent import Agent
from models import MetricNames, Roles


def create_agent(
    *,
    llm_responses: list | None = None,
    tools: list | None = None,
    guardrails: list | None = None,
    response_parsers: list | None = None,
    num_iterations: int = 3,
):
    llm_client = SimpleNamespace(
        model="test-model",
        create=AsyncMock(
            side_effect=llm_responses
            or [
                {
                    "choices": [
                        {
                            "message": {
                                "role": "assistant",
                                "content": "Final response",
                            },
                        },
                    ],
                    "usage": {
                        "prompt_tokens": 10,
                        "completion_tokens": 5,
                    },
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
                    "usage": {
                        "prompt_tokens": 15,
                        "completion_tokens": 8,
                    },
                },
            ],
        ),
    )

    queue = SimpleNamespace(put=AsyncMock())

    prompt_provider = SimpleNamespace(
        system="System prompt",
        final_user="Return final response",
        format_user=Mock(return_value="User prompt"),
        parse_final_response=Mock(
            return_value={"result": "success"},
        ),
    )

    skill_repository = SimpleNamespace(
        list=AsyncMock(return_value=[{"name": "python"}]),
    )

    agent = Agent(
        llm_client=llm_client,
        queue=queue,
        prompt_provider=prompt_provider,
        skill_repository=skill_repository,
        tools=tools or [],
        guardrails=guardrails or [],
        response_parsers=response_parsers or [],
        num_iterations=num_iterations,
    )

    return (
        agent,
        llm_client,
        queue,
        prompt_provider,
        skill_repository,
    )


@pytest.mark.asyncio
async def test_agent_run() -> None:
    (
        agent,
        llm_client,
        queue,
        prompt_provider,
        skill_repository,
    ) = create_agent()

    context = {"task": "Implement feature"}

    result = await agent.run(context)

    assert result["final"] == {"result": "success"}
    assert len(result["messages"]) == 5
    assert len(result["metrics"]) == 2

    assert result["messages"][0] == {
        "role": Roles.SYSTEM,
        "content": "System prompt",
    }
    assert result["messages"][1] == {
        "role": Roles.USER,
        "content": "User prompt",
    }
    assert result["messages"][2]["role"] == Roles.ASSISTANT
    assert result["messages"][2]["content"] == "Final response"
    assert result["messages"][3] == {
        "role": Roles.USER,
        "content": "Return final response",
    }
    assert result["messages"][4]["role"] == Roles.ASSISTANT
    assert result["messages"][4]["content"] == '{"result": "success"}'

    assert llm_client.create.await_count == 2

    skill_repository.list.assert_awaited_once_with()
    prompt_provider.format_user.assert_called_once_with(
        context,
        [{"name": "python"}],
    )
    prompt_provider.parse_final_response.assert_called_once_with(
        '{"result": "success"}',
    )

    assert queue.put.await_count == 2

    events = [call.args[0]["data"]["event"] for call in queue.put.await_args_list]
    assert events == ["started", "completed"]


@pytest.mark.asyncio
async def test_agent_run_passes_tool_schemas_to_llm() -> None:
    tool = SimpleNamespace(
        name="read",
        get_openai_schema=Mock(
            return_value={"type": "function", "function": {"name": "read"}},
        ),
        execute=AsyncMock(return_value={"content": "file content"}),
    )

    (
        agent,
        llm_client,
        _,
        _,
        _,
    ) = create_agent(tools=[tool])

    await agent.run({})

    tool.get_openai_schema.assert_called_once_with()

    assert llm_client.create.await_count == 2

    for call in llm_client.create.await_args_list:
        assert call.kwargs["tools"] == [
            {"type": "function", "function": {"name": "read"}},
        ]


@pytest.mark.asyncio
async def test_agent_run_executes_tool_call() -> None:
    tool = SimpleNamespace(
        name="read",
        get_openai_schema=Mock(return_value={"name": "read"}),
        execute=AsyncMock(return_value={"content": "file content"}),
    )

    llm_responses = [
        {
            "choices": [
                {
                    "message": {
                        "role": "assistant",
                        "content": None,
                        "tool_calls": [
                            {
                                "id": "call-1",
                                "function": {
                                    "name": "read",
                                    "arguments": '{"path": "README.md"}',
                                },
                            },
                        ],
                    },
                },
            ],
            "usage": {},
        },
        {
            "choices": [
                {
                    "message": {
                        "role": "assistant",
                        "content": "Tool execution completed",
                    },
                },
            ],
            "usage": {},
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
            "usage": {},
        },
    ]

    (
        agent,
        llm_client,
        queue,
        _,
        _,
    ) = create_agent(
        llm_responses=llm_responses,
        tools=[tool],
    )

    result = await agent.run({})

    tool.execute.assert_awaited_once_with(
        {"path": "README.md"},
    )

    tool_message = next(message for message in result["messages"] if message.get("role") == Roles.TOOL)

    assert tool_message["tool_call_id"] == "call-1"
    assert json.loads(tool_message["content"]) == {
        "content": "file content",
    }

    assert llm_client.create.await_count == 3
    assert queue.put.await_count == 2


@pytest.mark.asyncio
async def test_agent_run_checks_guardrails_before_tool_execution() -> None:
    tool = SimpleNamespace(
        name="read",
        get_openai_schema=Mock(return_value={"name": "read"}),
        execute=AsyncMock(return_value={"content": "ok"}),
    )

    guardrail = SimpleNamespace(check=Mock())

    tool_call = {
        "id": "call-1",
        "function": {
            "name": "read",
            "arguments": '{"path": "README.md"}',
        },
    }

    llm_responses = [
        {
            "choices": [
                {
                    "message": {
                        "role": "assistant",
                        "content": None,
                        "tool_calls": [tool_call],
                    },
                },
            ],
            "usage": {},
        },
        {
            "choices": [
                {
                    "message": {
                        "role": "assistant",
                        "content": "Done",
                    },
                },
            ],
            "usage": {},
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
            "usage": {},
        },
    ]

    agent, _, _, _, _ = create_agent(
        llm_responses=llm_responses,
        tools=[tool],
        guardrails=[guardrail],
    )

    await agent.run({})

    guardrail.check.assert_called_once_with(
        tool_call=tool_call,
    )
    tool.execute.assert_awaited_once_with(
        {"path": "README.md"},
    )


@pytest.mark.asyncio
async def test_agent_run_returns_tool_error_for_invalid_json() -> None:
    tool = SimpleNamespace(
        name="read",
        get_openai_schema=Mock(return_value={"name": "read"}),
        execute=AsyncMock(),
    )

    llm_responses = [
        {
            "choices": [
                {
                    "message": {
                        "role": "assistant",
                        "content": None,
                        "tool_calls": [
                            {
                                "id": "call-1",
                                "function": {
                                    "name": "read",
                                    "arguments": "{invalid",
                                },
                            },
                        ],
                    },
                },
            ],
            "usage": {},
        },
        {
            "choices": [
                {
                    "message": {
                        "role": "assistant",
                        "content": "Done",
                    },
                },
            ],
            "usage": {},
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
            "usage": {},
        },
    ]

    agent, _, queue, _, _ = create_agent(
        llm_responses=llm_responses,
        tools=[tool],
    )

    result = await agent.run({})

    tool.execute.assert_not_awaited()

    tool_message = next(message for message in result["messages"] if message.get("role") == Roles.TOOL)

    assert json.loads(tool_message["content"])["error_type"] == ("JSONDecodeError")

    error_event = queue.put.await_args_list[1].args[0]

    assert error_event["data"]["source"] == "tool"
    assert error_event["data"]["event"] == "execution_failed"


@pytest.mark.asyncio
async def test_agent_run_returns_error_for_unknown_tool() -> None:
    tool_call = {
        "id": "call-1",
        "function": {
            "name": "unknown",
            "arguments": "{}",
        },
    }

    llm_responses = [
        {
            "choices": [
                {
                    "message": {
                        "role": "assistant",
                        "content": None,
                        "tool_calls": [tool_call],
                    },
                },
            ],
            "usage": {},
        },
        {
            "choices": [
                {
                    "message": {
                        "role": "assistant",
                        "content": "Done",
                    },
                },
            ],
            "usage": {},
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
            "usage": {},
        },
    ]

    agent, _, queue, _, _ = create_agent(
        llm_responses=llm_responses,
    )

    result = await agent.run({})

    tool_message = next(message for message in result["messages"] if message.get("role") == Roles.TOOL)

    assert json.loads(tool_message["content"]) == {
        "error_type": "ValueError",
        "error": "Unknown tool: unknown",
    }

    error_event = queue.put.await_args_list[1].args[0]

    assert error_event["data"]["event"] == "execution_failed"


@pytest.mark.asyncio
async def test_agent_run_handles_tool_execution_error() -> None:
    tool = SimpleNamespace(
        name="read",
        get_openai_schema=Mock(return_value={"name": "read"}),
        execute=AsyncMock(side_effect=RuntimeError("Tool failed")),
    )

    llm_responses = [
        {
            "choices": [
                {
                    "message": {
                        "role": "assistant",
                        "content": None,
                        "tool_calls": [
                            {
                                "id": "call-1",
                                "function": {
                                    "name": "read",
                                    "arguments": '{"path": "README.md"}',
                                },
                            },
                        ],
                    },
                },
            ],
            "usage": {},
        },
        {
            "choices": [
                {
                    "message": {
                        "role": "assistant",
                        "content": "Done",
                    },
                },
            ],
            "usage": {},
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
            "usage": {},
        },
    ]

    agent, _, queue, _, _ = create_agent(
        llm_responses=llm_responses,
        tools=[tool],
    )

    result = await agent.run({})

    tool.execute.assert_awaited_once_with(
        {"path": "README.md"},
    )

    tool_message = next(message for message in result["messages"] if message.get("role") == Roles.TOOL)

    assert json.loads(tool_message["content"]) == {
        "error_type": "RuntimeError",
        "error": "Tool failed",
    }

    error_event = queue.put.await_args_list[1].args[0]

    assert error_event["data"]["details"]["error"] == "Tool failed"


@pytest.mark.asyncio
async def test_agent_run_raises_when_llm_request_fails() -> None:
    llm_client = SimpleNamespace(
        model="test-model",
        create=AsyncMock(
            side_effect=RuntimeError("LLM unavailable"),
        ),
    )

    queue = SimpleNamespace(put=AsyncMock())

    prompt_provider = SimpleNamespace(
        system="System",
        final_user="Final",
        format_user=Mock(return_value="User"),
        parse_final_response=Mock(),
    )

    skill_repository = SimpleNamespace(
        list=AsyncMock(return_value=[]),
    )

    agent = Agent(
        llm_client=llm_client,
        queue=queue,
        prompt_provider=prompt_provider,
        skill_repository=skill_repository,
        tools=[],
        guardrails=[],
        response_parsers=[],
        num_iterations=3,
    )

    with pytest.raises(RuntimeError, match="LLM unavailable"):
        await agent.run({})

    assert queue.put.await_count == 2

    error_event = queue.put.await_args_list[1].args[0]

    assert error_event["data"]["source"] == "llm"
    assert error_event["data"]["event"] == "request_failed"


@pytest.mark.asyncio
async def test_agent_run_propagates_cancellation() -> None:
    llm_client = SimpleNamespace(
        model="test-model",
        create=AsyncMock(
            side_effect=asyncio.CancelledError,
        ),
    )

    queue = SimpleNamespace(put=AsyncMock())

    prompt_provider = SimpleNamespace(
        system="System",
        final_user="Final",
        format_user=Mock(return_value="User"),
        parse_final_response=Mock(),
    )

    skill_repository = SimpleNamespace(
        list=AsyncMock(return_value=[]),
    )

    agent = Agent(
        llm_client=llm_client,
        queue=queue,
        prompt_provider=prompt_provider,
        skill_repository=skill_repository,
        tools=[],
        guardrails=[],
        response_parsers=[],
        num_iterations=3,
    )

    with pytest.raises(asyncio.CancelledError):
        await agent.run({})

    assert queue.put.await_count == 1


@pytest.mark.asyncio
async def test_agent_run_uses_response_parsers() -> None:
    parser = SimpleNamespace(
        parse=Mock(
            side_effect=lambda response: {
                **response,
                "content": response["content"].upper(),
            },
        ),
    )

    llm_responses = [
        {
            "choices": [
                {
                    "message": {
                        "role": "assistant",
                        "content": "intermediate",
                    },
                },
            ],
            "usage": {},
        },
        {
            "choices": [
                {
                    "message": {
                        "role": "assistant",
                        "content": "final",
                    },
                },
            ],
            "usage": {},
        },
    ]

    agent, _, _, prompt_provider, _ = create_agent(
        llm_responses=llm_responses,
        response_parsers=[parser],
    )

    result = await agent.run({})

    assert result["messages"][2]["content"] == "INTERMEDIATE"
    assert result["messages"][4]["content"] == "FINAL"

    prompt_provider.parse_final_response.assert_called_once_with(
        "FINAL",
    )
    assert parser.parse.call_count == 2


@pytest.mark.asyncio
async def test_agent_run_stops_after_max_iterations() -> None:
    tool = SimpleNamespace(
        name="read",
        get_openai_schema=Mock(return_value={"name": "read"}),
        execute=AsyncMock(return_value={"content": "ok"}),
    )

    llm_responses = [
        {
            "choices": [
                {
                    "message": {
                        "role": "assistant",
                        "content": None,
                        "tool_calls": [
                            {
                                "id": f"call-{index}",
                                "function": {
                                    "name": "read",
                                    "arguments": "{}",
                                },
                            },
                        ],
                    },
                },
            ],
            "usage": {},
        }
        for index in range(2)
    ]

    llm_responses.append(
        {
            "choices": [
                {
                    "message": {
                        "role": "assistant",
                        "content": '{"result": "success"}',
                    },
                },
            ],
            "usage": {},
        },
    )

    agent, llm_client, _, _, _ = create_agent(
        llm_responses=llm_responses,
        tools=[tool],
        num_iterations=2,
    )

    result = await agent.run({})

    assert llm_client.create.await_count == 3
    assert tool.execute.await_count == 2
    assert len(result["metrics"]) == 3
    assert result["final"] == {"result": "success"}


@pytest.mark.asyncio
async def test_agent_run_records_usage_metrics() -> None:
    llm_responses = [
        {
            "choices": [
                {
                    "message": {
                        "role": "assistant",
                        "content": "Intermediate",
                    },
                },
            ],
            "usage": {
                "prompt_tokens": 12,
                "completion_tokens": 7,
            },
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
            "usage": {
                "prompt_tokens": 20,
                "completion_tokens": 10,
            },
        },
    ]

    agent, _, _, _, _ = create_agent(
        llm_responses=llm_responses,
    )

    result = await agent.run({})

    assert len(result["metrics"]) == 2

    assert result["metrics"][0][MetricNames.REQUEST_TOKENS] == 12
    assert result["metrics"][0][MetricNames.RESPONSE_TOKENS] == 7

    assert result["metrics"][1][MetricNames.REQUEST_TOKENS] == 20
    assert result["metrics"][1][MetricNames.RESPONSE_TOKENS] == 10
