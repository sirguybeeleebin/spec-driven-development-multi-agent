import json
from unittest.mock import Mock

import pytest

from internal.agents.implementer import ImplementerAgent
from internal.models import Role


@pytest.fixture
def llm():
    return Mock()


@pytest.fixture
def tool():
    tool = Mock()
    tool.name = "read_file"
    tool.get_openai_schema.return_value = {
        "type": "function",
        "function": {"name": "read_file"},
    }
    tool.execute.return_value = {"content": "file content"}
    return tool


@pytest.fixture
def guardrail():
    return Mock()


@pytest.fixture
def prompt_provider():
    provider = Mock()
    provider.system = "system prompt"
    provider.final_user = "final prompt"
    provider.format_user.return_value = "user prompt"
    provider.parse_final_response.return_value = {"status": "completed"}
    return provider


@pytest.fixture
def agent(llm, tool, guardrail, prompt_provider):
    return ImplementerAgent(
        llm=llm,
        tools=[tool],
        guardrails=[guardrail],
        prompt_provider=prompt_provider,
        num_iterations=3,
    )


@pytest.fixture
def run_args():
    return {
        "root": "/project",
        "goal": "Implement user registration",
        "current_fqn": "app.services.UserService",
        "current_interface": {
            "fqn": "app.services.UserService",
            "type": "class",
            "description": "User service",
            "steps": ["Validate input", "Create user"],
            "returns": "User",
            "interface": {
                "language": "python",
                "code": "class UserService: ...",
            },
        },
        "related_interfaces": [
            {
                "fqn": "app.repositories.UserRepository",
                "type": "class",
                "description": "User repository",
            },
        ],
        "sequence": {"steps": ["implement", "test"]},
        "constitution": "Project constitution",
        "researcher_agent_results": {
            "findings": ["Use existing repository"],
        },
        "skills": [
            {
                "name": "python",
                "description": "Python development",
            },
        ],
    }


def test_run_builds_initial_messages(
    agent,
    llm,
    prompt_provider,
    run_args,
):
    response = {
        "role": "assistant",
        "content": '{"status": "completed"}',
    }
    llm.complete.side_effect = [
        (response, {"tokens": 10}),
        (response, {"tokens": 5}),
    ]

    result = agent.run(**run_args)

    prompt_provider.format_user.assert_called_once_with(**run_args)
    assert result["messages"][0] == {
        "role": Role.SYSTEM,
        "content": "system prompt",
    }
    assert result["messages"][1] == {
        "role": Role.USER,
        "content": "user prompt",
    }


def test_run_returns_parsed_final_response(agent, llm, run_args):
    response = {
        "role": "assistant",
        "content": '{"status": "completed"}',
    }
    llm.complete.side_effect = [
        (response, {"tokens": 10}),
        (response, {"tokens": 5}),
    ]

    result = agent.run(**run_args)

    assert result["final"] == {"status": "completed"}
    assert result["messages"][-1] == response


def test_run_parses_final_response_content(
    agent,
    llm,
    prompt_provider,
    run_args,
):
    response = {
        "role": "assistant",
        "content": '{"status": "completed"}',
    }
    llm.complete.side_effect = [
        (response, {}),
        (response, {}),
    ]

    agent.run(**run_args)

    prompt_provider.parse_final_response.assert_called_once_with(
        response["content"],
    )


def test_run_stops_when_response_has_no_tool_calls(
    agent,
    llm,
    run_args,
):
    response = {
        "role": "assistant",
        "content": "Implementation completed",
    }
    final_response = {
        "role": "assistant",
        "content": '{"status": "completed"}',
    }
    llm.complete.side_effect = [
        (response, {"tokens": 10}),
        (final_response, {"tokens": 5}),
    ]

    result = agent.run(**run_args)

    assert llm.complete.call_count == 2
    assert result["metrics"] == [
        {"tokens": 10},
        {"tokens": 5},
    ]


def test_run_executes_tool_call(
    agent,
    llm,
    tool,
    guardrail,
    run_args,
):
    tool_call = {
        "id": "call-1",
        "type": "function",
        "function": {
            "name": "read_file",
            "arguments": '{"path": "README.md"}',
        },
    }
    llm.complete.side_effect = [
        (
            {
                "role": "assistant",
                "content": None,
                "tool_calls": [tool_call],
            },
            {"tokens": 10},
        ),
        (
            {
                "role": "assistant",
                "content": "Implementation completed",
            },
            {"tokens": 5},
        ),
        (
            {
                "role": "assistant",
                "content": '{"status": "completed"}',
            },
            {"tokens": 3},
        ),
    ]

    result = agent.run(**run_args)

    guardrail.check.assert_called_once_with(tool_call=tool_call)
    tool.execute.assert_called_once_with({"path": "README.md"})

    tool_message = next(message for message in result["messages"] if message.get("role") == Role.TOOL)
    assert tool_message == {
        "role": Role.TOOL,
        "tool_call_id": "call-1",
        "content": json.dumps(
            {"content": "file content"},
            ensure_ascii=False,
        ),
    }


def test_run_checks_all_guardrails_for_tool_call(
    llm,
    tool,
    prompt_provider,
    run_args,
):
    guardrails = [Mock(), Mock()]
    agent = ImplementerAgent(
        llm=llm,
        tools=[tool],
        guardrails=guardrails,
        prompt_provider=prompt_provider,
        num_iterations=1,
    )
    tool_call = {
        "id": "call-1",
        "function": {
            "name": "read_file",
            "arguments": "{}",
        },
    }
    llm.complete.side_effect = [
        (
            {"role": "assistant", "tool_calls": [tool_call]},
            {},
        ),
        (
            {"role": "assistant", "content": '{"status": "completed"}'},
            {},
        ),
    ]

    agent.run(**run_args)

    for guardrail in guardrails:
        guardrail.check.assert_called_once_with(tool_call=tool_call)


def test_run_adds_tool_execution_error_to_messages(
    agent,
    llm,
    tool,
    run_args,
):
    tool.execute.side_effect = RuntimeError("Tool failed")
    tool_call = {
        "id": "call-1",
        "function": {
            "name": "read_file",
            "arguments": "{}",
        },
    }
    llm.complete.side_effect = [
        (
            {"role": "assistant", "tool_calls": [tool_call]},
            {},
        ),
        (
            {"role": "assistant", "content": "Implementation completed"},
            {},
        ),
        (
            {"role": "assistant", "content": '{"status": "completed"}'},
            {},
        ),
    ]

    result = agent.run(**run_args)

    tool_message = next(message for message in result["messages"] if message.get("role") == Role.TOOL)
    assert json.loads(tool_message["content"]) == {
        "error": "Tool failed",
    }


def test_run_passes_tool_schemas_to_llm(
    agent,
    llm,
    tool,
    run_args,
):
    response = {
        "role": "assistant",
        "content": '{"status": "completed"}',
    }
    llm.complete.side_effect = [
        (response, {}),
        (response, {}),
    ]

    agent.run(**run_args)

    assert all(call.kwargs["tools"] == [tool.get_openai_schema.return_value] for call in llm.complete.call_args_list)


def test_run_respects_num_iterations(
    llm,
    tool,
    guardrail,
    prompt_provider,
    run_args,
):
    agent = ImplementerAgent(
        llm=llm,
        tools=[tool],
        guardrails=[guardrail],
        prompt_provider=prompt_provider,
        num_iterations=2,
    )
    tool_call = {
        "id": "call-1",
        "function": {
            "name": "read_file",
            "arguments": "{}",
        },
    }
    llm.complete.side_effect = [
        ({"role": "assistant", "tool_calls": [tool_call]}, {}),
        ({"role": "assistant", "tool_calls": [tool_call]}, {}),
        (
            {"role": "assistant", "content": '{"status": "completed"}'},
            {},
        ),
    ]

    result = agent.run(**run_args)

    assert llm.complete.call_count == 3
    assert len(result["metrics"]) == 3


def test_run_appends_final_prompt_before_final_llm_call(
    agent,
    llm,
    run_args,
):
    first_response = {
        "role": "assistant",
        "content": "Implementation completed",
    }
    final_response = {
        "role": "assistant",
        "content": '{"status": "completed"}',
    }
    llm.complete.side_effect = [
        (first_response, {}),
        (final_response, {}),
    ]

    agent.run(**run_args)

    final_call_messages = llm.complete.call_args_list[1].kwargs["messages"]

    assert final_call_messages[-2] == {
        "role": Role.USER,
        "content": "final prompt",
    }
    assert final_call_messages[-1] == final_response


def test_run_collects_metrics_from_all_llm_calls(
    agent,
    llm,
    run_args,
):
    response = {
        "role": "assistant",
        "content": '{"status": "completed"}',
    }
    llm.complete.side_effect = [
        (response, {"prompt_tokens": 10}),
        (response, {"prompt_tokens": 5}),
    ]

    result = agent.run(**run_args)

    assert result["metrics"] == [
        {"prompt_tokens": 10},
        {"prompt_tokens": 5},
    ]


def test_run_does_not_execute_tools_when_no_tool_calls(
    agent,
    llm,
    tool,
    run_args,
):
    response = {
        "role": "assistant",
        "content": "Implementation completed",
    }
    final_response = {
        "role": "assistant",
        "content": '{"status": "completed"}',
    }
    llm.complete.side_effect = [
        (response, {}),
        (final_response, {}),
    ]

    agent.run(**run_args)

    tool.execute.assert_not_called()


def test_run_propagates_guardrail_error(
    agent,
    llm,
    guardrail,
    run_args,
):
    guardrail.check.side_effect = ValueError("Blocked")
    tool_call = {
        "id": "call-1",
        "function": {
            "name": "read_file",
            "arguments": "{}",
        },
    }
    llm.complete.return_value = (
        {"role": "assistant", "tool_calls": [tool_call]},
        {},
    )

    with pytest.raises(ValueError, match="Blocked"):
        agent.run(**run_args)

    guardrail.check.assert_called_once_with(tool_call=tool_call)
    assert llm.complete.call_count == 1


def test_run_propagates_invalid_tool_arguments(
    agent,
    llm,
    run_args,
):
    tool_call = {
        "id": "call-1",
        "function": {
            "name": "read_file",
            "arguments": "invalid json",
        },
    }
    llm.complete.return_value = (
        {"role": "assistant", "tool_calls": [tool_call]},
        {},
    )

    with pytest.raises(json.JSONDecodeError):
        agent.run(**run_args)
