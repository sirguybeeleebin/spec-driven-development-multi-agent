import json
from unittest.mock import Mock

import pytest

from internal.agents.researcher import ResearcherAgent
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
    return ResearcherAgent(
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
        "tree": "project tree",
        "task_id": "001",
        "goal": "Implement feature",
        "participants": [{"fqn": "app.Service"}],
        "sequence": {"steps": ["implement"]},
        "skills": [{"name": "python", "description": "Python skill"}],
    }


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
                "content": "Research completed",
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
            {"role": "assistant", "content": "Research completed"},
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


def test_run_appends_final_prompt_before_final_llm_call(
    agent,
    llm,
    run_args,
):
    first_response = {
        "role": "assistant",
        "content": "Research completed",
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
