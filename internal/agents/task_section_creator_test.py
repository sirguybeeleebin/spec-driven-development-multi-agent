from unittest.mock import Mock

import pytest

from internal.agents.task_section_creator import TaskSectionCreatorAgent
from internal.models import Role


@pytest.fixture
def llm():
    return Mock()


@pytest.fixture
def task_prompt_provider():
    return create_prompt_provider("task")


@pytest.fixture
def participant_prompt_provider():
    return create_prompt_provider("participants")


@pytest.fixture
def sequence_prompt_provider():
    return create_prompt_provider("sequence")


@pytest.fixture
def gherkin_prompt_provider():
    return create_prompt_provider("gherkins")


def create_prompt_provider(section):
    provider = Mock()
    provider.system = f"{section} system prompt"
    provider.final_user = f"{section} final prompt"
    provider.format_user.return_value = f"{section} user prompt"
    provider.parse_final_response.return_value = {
        "section": section,
        "content": "generated content",
    }
    return provider


@pytest.fixture
def prompt_providers(
    task_prompt_provider,
    participant_prompt_provider,
    sequence_prompt_provider,
    gherkin_prompt_provider,
):
    return {
        "task": task_prompt_provider,
        "participants": participant_prompt_provider,
        "sequence": sequence_prompt_provider,
        "gherkins": gherkin_prompt_provider,
    }


@pytest.fixture
def agent(llm, prompt_providers):
    return TaskSectionCreatorAgent(
        llm=llm,
        task_prompt_provider=prompt_providers["task"],
        participant_prompt_provider=prompt_providers["participants"],
        sequence_prompt_provider=prompt_providers["sequence"],
        gherkin_prompt_provider=prompt_providers["gherkins"],
    )


@pytest.fixture
def run_args():
    return {
        "task_id": "001_create_user",
        "section": "task",
        "comment": "Add user creation",
        "content": "# Task\nCreate a user",
        "history": [
            {
                "role": Role.USER,
                "content": "Previous user message",
            },
            {
                "role": Role.ASSISTANT,
                "content": "Previous assistant response",
            },
        ],
    }


def test_run_uses_task_prompt_provider(
    agent,
    llm,
    task_prompt_provider,
    prompt_providers,
    run_args,
):
    llm.complete.side_effect = [
        ({"role": "assistant", "content": "draft"}, {"tokens": 10}),
        (
            {"role": "assistant", "content": '{"section": "task"}'},
            {"tokens": 5},
        ),
    ]

    agent.run(**run_args)

    task_prompt_provider.format_user.assert_called_once_with(
        task_id=run_args["task_id"],
        section="task",
        comment=run_args["comment"],
        content=run_args["content"],
    )
    for section, provider in prompt_providers.items():
        if section != "task":
            provider.format_user.assert_not_called()


@pytest.mark.parametrize(
    ("section", "provider_name"),
    [
        ("task", "task"),
        ("participants", "participants"),
        ("sequence", "sequence"),
        ("gherkins", "gherkins"),
    ],
)
def test_run_selects_prompt_provider_for_section(
    agent,
    llm,
    prompt_providers,
    run_args,
    section,
    provider_name,
):
    run_args["section"] = section
    response = {
        "role": "assistant",
        "content": '{"section": "generated"}',
    }
    llm.complete.side_effect = [
        (response, {}),
        (response, {}),
    ]

    agent.run(**run_args)

    prompt_providers[provider_name].format_user.assert_called_once()
    prompt_providers[provider_name].parse_final_response.assert_called_once_with(
        response["content"],
    )


def test_run_builds_messages_with_history(
    agent,
    llm,
    run_args,
):
    first_response = {
        "role": "assistant",
        "content": "draft",
    }
    final_response = {
        "role": "assistant",
        "content": '{"section": "task"}',
    }
    llm.complete.side_effect = [
        (first_response, {}),
        (final_response, {}),
    ]

    result = agent.run(**run_args)

    assert result["messages"][:4] == [
        {
            "role": Role.SYSTEM,
            "content": "task system prompt",
        },
        *run_args["history"],
        {
            "role": Role.USER,
            "content": "task user prompt",
        },
    ]


def test_run_appends_final_prompt_before_second_llm_call(
    agent,
    llm,
    run_args,
):
    first_response = {
        "role": "assistant",
        "content": "draft",
    }
    final_response = {
        "role": "assistant",
        "content": '{"section": "task"}',
    }
    llm.complete.side_effect = [
        (first_response, {}),
        (final_response, {}),
    ]

    agent.run(**run_args)

    final_call_messages = llm.complete.call_args_list[1].kwargs["messages"]

    assert final_call_messages[-2] == {
        "role": Role.USER,
        "content": "task final prompt",
    }
    assert final_call_messages[-1] == final_response


def test_run_calls_llm_twice(agent, llm, run_args):
    response = {
        "role": "assistant",
        "content": '{"section": "task"}',
    }
    llm.complete.side_effect = [
        (response, {"tokens": 10}),
        (response, {"tokens": 5}),
    ]

    agent.run(**run_args)

    assert llm.complete.call_count == 2
    for call in llm.complete.call_args_list:
        assert call.kwargs == {
            "messages": call.kwargs["messages"],
        }


def test_run_returns_parsed_final_response(
    agent,
    llm,
    task_prompt_provider,
    run_args,
):
    response = {
        "role": "assistant",
        "content": '{"section": "task"}',
    }
    llm.complete.side_effect = [
        ({"role": "assistant", "content": "draft"}, {}),
        (response, {}),
    ]

    result = agent.run(**run_args)

    assert result["final"] == {
        "section": "task",
        "content": "generated content",
    }
    task_prompt_provider.parse_final_response.assert_called_once_with(
        response["content"],
    )


def test_run_collects_metrics_from_both_llm_calls(
    agent,
    llm,
    run_args,
):
    response = {
        "role": "assistant",
        "content": '{"section": "task"}',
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


def test_run_returns_complete_message_history(
    agent,
    llm,
    run_args,
):
    first_response = {
        "role": "assistant",
        "content": "draft",
    }
    final_response = {
        "role": "assistant",
        "content": '{"section": "task"}',
    }
    llm.complete.side_effect = [
        (first_response, {}),
        (final_response, {}),
    ]

    result = agent.run(**run_args)

    assert result["messages"] == [
        {
            "role": Role.SYSTEM,
            "content": "task system prompt",
        },
        *run_args["history"],
        {
            "role": Role.USER,
            "content": "task user prompt",
        },
        first_response,
        {
            "role": Role.USER,
            "content": "task final prompt",
        },
        final_response,
    ]


@pytest.mark.parametrize(
    "section",
    ["unknown", "", "TASK"],
)
def test_run_rejects_unknown_section(agent, llm, run_args, section):
    run_args["section"] = section

    with pytest.raises(KeyError):
        agent.run(**run_args)

    llm.complete.assert_not_called()
