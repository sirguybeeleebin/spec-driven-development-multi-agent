from __future__ import annotations

from pathlib import Path
from unittest.mock import Mock

import pytest
import yaml

import internal.factories.task as run_module
from internal.models import Agents, Tools


def create_args(**kwargs: str) -> dict:
    return kwargs


def create_agent_config(
    tools: list[str | Tools] | None = None,
    max_iterations: int = 5,
) -> dict:
    return {
        "provider": {
            "base_url": "http://localhost:8000/v1",
            "api_key": "test-key",
            "model": "test-model",
            "temperature": 0.2,
            "max_tokens": 2048,
        },
        "tools": [tool.value if isinstance(tool, Tools) else tool for tool in (tools or [])],
        "max_iterations": max_iterations,
    }


def create_project_config() -> dict:
    return {
        "agents": {
            Agents.RESEARCHER.value: create_agent_config(),
            Agents.IMPLEMENTER.value: create_agent_config(),
            Agents.TESTER.value: create_agent_config(),
            Agents.FIXER.value: create_agent_config(),
        },
    }


def write_project_config(
    root: Path,
    config: dict,
) -> None:
    (root / "AGENT.yaml").write_text(
        yaml.safe_dump(config, sort_keys=False),
        encoding="utf-8",
    )


def test_list_tasks_factory_creates_command(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    writer = Mock()
    repository = Mock()
    command = Mock()

    repository_constructor = Mock(return_value=repository)
    command_constructor = Mock(return_value=command)

    monkeypatch.setattr(
        run_module,
        "TaskRepository",
        repository_constructor,
    )
    monkeypatch.setattr(
        run_module,
        "ListTasksCommand",
        command_constructor,
    )

    result = run_module.ListTasksFactory().create_components(
        create_args(root=str(tmp_path)),
        writer,
    )

    assert result is command

    repository_constructor.assert_called_once_with(
        root=tmp_path,
    )
    command_constructor.assert_called_once_with(
        repository=repository,
        writer=writer,
    )


def test_list_tasks_factory_creates_empty_inputs() -> None:
    result = run_module.ListTasksFactory().create_inputs(
        create_args(
            root="/project",
            task_id="task-1",
        ),
    )

    assert result == {}


def test_cancel_task_factory_creates_command() -> None:
    writer = Mock()
    command = Mock()
    command_constructor = Mock(return_value=command)

    original_constructor = run_module.CancelTaskCommand

    try:
        run_module.CancelTaskCommand = command_constructor

        result = run_module.CancelTaskFactory().create_components(
            create_args(
                root="/project",
                execution_id="execution-1",
            ),
            writer,
        )
    finally:
        run_module.CancelTaskCommand = original_constructor

    assert result is command
    command_constructor.assert_called_once_with(
        writer=writer,
    )


def test_cancel_task_factory_creates_inputs() -> None:
    result = run_module.CancelTaskFactory().create_inputs(
        create_args(
            execution_id="execution-1",
        ),
    )

    assert result == {
        "execution_id": "execution-1",
    }


@pytest.mark.parametrize(
    ("agent_name", "provider_class_name", "system", "user", "final"),
    [
        (
            Agents.RESEARCHER,
            "ResearcherAgentPromptProvider",
            "RESEARCHER_SYSTEM",
            "RESEARCHER_USER_TEMPLATE",
            "RESEARCHER_FINAL",
        ),
        (
            Agents.IMPLEMENTER,
            "ImplementerAgentPromptProvider",
            "IMPLEMENTER_SYSTEM",
            "IMPLEMENTER_USER_TEMPLATE",
            "IMPLEMENTER_FINAL",
        ),
        (
            Agents.TESTER,
            "TesterAgentPromptProvider",
            "TESTER_SYSTEM",
            "TESTER_USER_TEMPLATE",
            "TESTER_FINAL",
        ),
        (
            Agents.FIXER,
            "FixerAgentPromptProvider",
            "FIXER_SYSTEM",
            "FIXER_USER_TEMPLATE",
            "FIXER_FINAL",
        ),
    ],
)
def test_run_task_factory_creates_four_agents(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    agent_name: Agents,
    provider_class_name: str,
    system: str,
    user: str,
    final: str,
) -> None:
    write_project_config(
        tmp_path,
        create_project_config(),
    )

    writer = Mock()
    client = Mock()
    agents = [Mock() for _ in range(4)]
    command = Mock()

    openai_constructor = Mock(return_value=client)
    agent_constructor = Mock(side_effect=agents)
    command_constructor = Mock(return_value=command)

    monkeypatch.setattr(
        run_module,
        "AsyncOpenAI",
        openai_constructor,
    )
    monkeypatch.setattr(
        run_module,
        "Agent",
        agent_constructor,
    )
    monkeypatch.setattr(
        run_module,
        "RunTaskCommand",
        command_constructor,
    )

    provider_constructor = Mock(
        wraps=getattr(run_module, provider_class_name),
    )

    monkeypatch.setattr(
        run_module,
        provider_class_name,
        provider_constructor,
    )

    result = run_module.RunTaskFactory().create_components(
        create_args(root=str(tmp_path)),
        writer,
    )

    assert result is command
    assert openai_constructor.call_count == 4
    assert agent_constructor.call_count == 4

    for call in openai_constructor.call_args_list:
        assert call.kwargs == {
            "base_url": "http://localhost:8000/v1",
            "api_key": "test-key",
        }

    provider_constructor.assert_called_once_with(
        system_template=getattr(run_module, system),
        user_template=getattr(run_module, user),
        final_prompt=getattr(run_module, final),
    )


def test_run_task_factory_passes_agents_to_command(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write_project_config(
        tmp_path,
        create_project_config(),
    )

    agents = [
        Mock(name="researcher"),
        Mock(name="implementer"),
        Mock(name="tester"),
        Mock(name="fixer"),
    ]

    agent_constructor = Mock(side_effect=agents)
    command = Mock()
    command_constructor = Mock(return_value=command)

    monkeypatch.setattr(
        run_module,
        "AsyncOpenAI",
        Mock(return_value=Mock()),
    )
    monkeypatch.setattr(
        run_module,
        "Agent",
        agent_constructor,
    )
    monkeypatch.setattr(
        run_module,
        "RunTaskCommand",
        command_constructor,
    )

    result = run_module.RunTaskFactory().create_components(
        create_args(root=str(tmp_path)),
        Mock(),
    )

    assert result is command

    command_constructor.assert_called_once_with(
        researcher_agent=agents[0],
        implementer_agent=agents[1],
        tester_agent=agents[2],
        fixer_agent=agents[3],
    )


def test_run_task_factory_creates_agent_with_provider_options(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    config = create_project_config()

    config["agents"][Agents.RESEARCHER.value]["provider"].update(
        {
            "temperature": 0.7,
            "max_tokens": 4096,
            "top_p": 0.9,
        },
    )

    write_project_config(tmp_path, config)

    agent_constructor = Mock()

    monkeypatch.setattr(
        run_module,
        "AsyncOpenAI",
        Mock(return_value=Mock()),
    )
    monkeypatch.setattr(
        run_module,
        "Agent",
        agent_constructor,
    )
    monkeypatch.setattr(
        run_module,
        "RunTaskCommand",
        Mock(),
    )

    run_module.RunTaskFactory().create_components(
        create_args(root=str(tmp_path)),
        Mock(),
    )

    first_agent_kwargs = agent_constructor.call_args_list[0].kwargs

    assert first_agent_kwargs["model"] == "test-model"
    assert first_agent_kwargs["opts"] == {
        "temperature": 0.7,
        "max_tokens": 4096,
        "top_p": 0.9,
    }


def test_run_task_factory_creates_tools_and_guardrails(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    config = create_project_config()

    config["agents"][Agents.RESEARCHER.value]["tools"] = [
        tool.value
        for tool in [
            Tools.BASH,
            Tools.READ,
            Tools.PATCH,
            Tools.APPEND,
            Tools.LOAD_SKILL,
        ]
    ]

    write_project_config(tmp_path, config)

    tools = {
        "BashTool": Mock(name="bash"),
        "ReadTool": Mock(name="read"),
        "PatchTool": Mock(name="patch"),
        "AppendTool": Mock(name="append"),
        "LoadSkillTool": Mock(name="load_skill"),
    }

    guardrails = {
        "BashGuardrail": Mock(name="bash_guardrail"),
        "WorkspaceGuardrail": Mock(name="workspace_guardrail"),
    }

    skill_repository = Mock()

    monkeypatch.setattr(
        run_module,
        "AsyncOpenAI",
        Mock(return_value=Mock()),
    )
    monkeypatch.setattr(
        run_module,
        "Agent",
        Mock(),
    )
    monkeypatch.setattr(
        run_module,
        "RunTaskCommand",
        Mock(),
    )
    monkeypatch.setattr(
        run_module,
        "SkillRepository",
        Mock(return_value=skill_repository),
    )

    tool_constructors = {}

    for name, instance in tools.items():
        constructor = Mock(return_value=instance)
        tool_constructors[name] = constructor

        monkeypatch.setattr(
            run_module,
            name,
            constructor,
        )

    guardrail_constructors = {}

    for name, instance in guardrails.items():
        constructor = Mock(return_value=instance)
        guardrail_constructors[name] = constructor

        monkeypatch.setattr(
            run_module,
            name,
            constructor,
        )

    run_module.RunTaskFactory().create_components(
        create_args(root=str(tmp_path)),
        Mock(),
    )

    first_agent_kwargs = run_module.Agent.call_args_list[0].kwargs

    assert first_agent_kwargs["tools"] == list(tools.values())
    assert first_agent_kwargs["guardrails"] == [
        guardrails["BashGuardrail"],
        guardrails["WorkspaceGuardrail"],
        guardrails["WorkspaceGuardrail"],
        guardrails["WorkspaceGuardrail"],
    ]

    tool_constructors["BashTool"].assert_called_once_with(
        root=tmp_path,
    )
    tool_constructors["ReadTool"].assert_called_once_with(
        root=tmp_path,
    )
    tool_constructors["PatchTool"].assert_called_once_with(
        root=tmp_path,
    )
    tool_constructors["AppendTool"].assert_called_once_with(
        root=tmp_path,
    )
    tool_constructors["LoadSkillTool"].assert_called_once_with(
        loader=skill_repository,
    )

    guardrail_constructors["BashGuardrail"].assert_called_once_with()
    assert guardrail_constructors["WorkspaceGuardrail"].call_count == 3

    assert first_agent_kwargs["skill_loader"] is skill_repository


def test_run_task_factory_creates_agents_without_tools(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write_project_config(
        tmp_path,
        create_project_config(),
    )

    agent_constructor = Mock()

    monkeypatch.setattr(
        run_module,
        "AsyncOpenAI",
        Mock(return_value=Mock()),
    )
    monkeypatch.setattr(
        run_module,
        "Agent",
        agent_constructor,
    )
    monkeypatch.setattr(
        run_module,
        "RunTaskCommand",
        Mock(),
    )

    run_module.RunTaskFactory().create_components(
        create_args(root=str(tmp_path)),
        Mock(),
    )

    assert agent_constructor.call_count == 4

    for call in agent_constructor.call_args_list:
        assert call.kwargs["tools"] == []
        assert call.kwargs["guardrails"] == []


def test_run_task_factory_passes_response_parsers(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write_project_config(
        tmp_path,
        create_project_config(),
    )

    agent_constructor = Mock()

    monkeypatch.setattr(
        run_module,
        "AsyncOpenAI",
        Mock(return_value=Mock()),
    )
    monkeypatch.setattr(
        run_module,
        "Agent",
        agent_constructor,
    )
    monkeypatch.setattr(
        run_module,
        "RunTaskCommand",
        Mock(),
    )

    run_module.RunTaskFactory().create_components(
        create_args(root=str(tmp_path)),
        Mock(),
    )

    assert agent_constructor.call_count == 4

    for call in agent_constructor.call_args_list:
        parsers = call.kwargs["response_parsers"]

        assert len(parsers) == 2
        assert isinstance(parsers[0], run_module.OpenAIResponseParser)
        assert isinstance(parsers[1], run_module.QwenResponseParser)


def test_run_task_factory_passes_writer_and_iterations(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    config = create_project_config()

    for index, agent_name in enumerate(
        [
            Agents.RESEARCHER,
            Agents.IMPLEMENTER,
            Agents.TESTER,
            Agents.FIXER,
        ],
        start=1,
    ):
        config["agents"][agent_name.value]["max_iterations"] = index

    write_project_config(tmp_path, config)

    writer = Mock()
    agent_constructor = Mock()

    monkeypatch.setattr(
        run_module,
        "AsyncOpenAI",
        Mock(return_value=Mock()),
    )
    monkeypatch.setattr(
        run_module,
        "Agent",
        agent_constructor,
    )
    monkeypatch.setattr(
        run_module,
        "RunTaskCommand",
        Mock(),
    )

    run_module.RunTaskFactory().create_components(
        create_args(root=str(tmp_path)),
        writer,
    )

    assert agent_constructor.call_count == 4

    for index, call in enumerate(
        agent_constructor.call_args_list,
        start=1,
    ):
        assert call.kwargs["writer"] is writer
        assert call.kwargs["num_iterations"] == index


def test_run_task_factory_raises_when_config_is_missing(
    tmp_path: Path,
) -> None:
    with pytest.raises(FileNotFoundError):
        run_module.RunTaskFactory().create_components(
            create_args(root=str(tmp_path)),
            Mock(),
        )


def test_run_task_factory_raises_when_agent_config_is_missing(
    tmp_path: Path,
) -> None:
    write_project_config(
        tmp_path,
        {"agents": {}},
    )

    with pytest.raises(KeyError):
        run_module.RunTaskFactory().create_components(
            create_args(root=str(tmp_path)),
            Mock(),
        )


def test_run_task_factory_creates_inputs(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    task_id = "task-1"

    (tmp_path / "AGENT.md").write_text(
        "Project constitution",
        encoding="utf-8",
    )

    tasks_path = tmp_path / "tasks"
    tasks_path.mkdir()

    (tasks_path / f"{task_id}.md").write_text(
        "Task specification",
        encoding="utf-8",
    )

    participant = Mock(name="participant")
    scenario = Mock(name="scenario")

    parser_results = {
        "parse_task_id": task_id,
        "parse_task_goal": "Implement checkout",
        "parse_participants": [participant],
        "parse_participant_returns": "Checkout result",
        "parse_participant_fqn": "app.CheckoutService",
        "parse_participant_type": "class",
        "parse_participant_description": "Checkout service",
        "parse_participant_steps": ["validate", "checkout"],
        "parse_participant_interface_language": "python",
        "parse_participant_interface_code": "class CheckoutService: ...",
        "parse_sequence_language": "python",
        "parse_sequence_code": "checkout.execute()",
        "parse_gherkin_scenarios": [scenario],
        "parse_gherkin_scenario": "Successful checkout",
        "parse_gherkin_fqns": ["app.CheckoutService"],
        "parse_gherkin_given": ["A valid cart"],
        "parse_gherkin_when": ["The customer checks out"],
        "parse_gherkin_then": ["The order is created"],
    }

    for parser_name, result in parser_results.items():
        monkeypatch.setattr(
            run_module,
            parser_name,
            Mock(return_value=result),
        )

    result = run_module.RunTaskFactory().create_inputs(
        create_args(
            root=str(tmp_path),
            task_id=task_id,
        ),
    )

    assert result == {
        "root": str(tmp_path),
        "constitution": "Project constitution",
        "task": {
            "id": "task-1",
            "goal": "Implement checkout",
        },
        "participants": [
            {
                "fqn": "app.CheckoutService",
                "type": "class",
                "description": "Checkout service",
                "steps": ["validate", "checkout"],
                "interface": {
                    "language": "python",
                    "code": "class CheckoutService: ...",
                },
                "returns": "Checkout result",
            },
        ],
        "sequence": {
            "language": "python",
            "code": "checkout.execute()",
        },
        "gherkin": [
            {
                "scenario": "Successful checkout",
                "fqn": ["app.CheckoutService"],
                "given": ["A valid cart"],
                "when": ["The customer checks out"],
                "then": ["The order is created"],
            },
        ],
    }


def test_run_task_factory_omits_optional_returns_and_sequence_fields(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    (tmp_path / "AGENT.md").write_text(
        "Project constitution",
        encoding="utf-8",
    )

    tasks_path = tmp_path / "tasks"
    tasks_path.mkdir()

    (tasks_path / "task-1.md").write_text(
        "Task specification",
        encoding="utf-8",
    )

    participant = Mock(name="participant")

    parser_results = {
        "parse_task_id": "task-1",
        "parse_task_goal": "Implement checkout",
        "parse_participants": [participant],
        "parse_participant_returns": None,
        "parse_participant_fqn": "app.CheckoutService",
        "parse_participant_type": "class",
        "parse_participant_description": "Checkout service",
        "parse_participant_steps": [],
        "parse_participant_interface_language": None,
        "parse_participant_interface_code": None,
        "parse_sequence_language": None,
        "parse_sequence_code": None,
        "parse_gherkin_scenarios": [],
    }

    for parser_name, result in parser_results.items():
        monkeypatch.setattr(
            run_module,
            parser_name,
            Mock(return_value=result),
        )

    result = run_module.RunTaskFactory().create_inputs(
        create_args(
            root=str(tmp_path),
            task_id="task-1",
        ),
    )

    assert result["participants"] == [
        {
            "fqn": "app.CheckoutService",
            "type": "class",
            "description": "Checkout service",
            "steps": [],
            "interface": {
                "language": None,
                "code": None,
            },
        },
    ]

    assert "returns" not in result["participants"][0]
    assert result["sequence"] == {}
    assert result["gherkin"] == []


def test_run_task_factory_reads_task_and_constitution(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    (tmp_path / "AGENT.md").write_text(
        "Constitution content",
        encoding="utf-8",
    )

    tasks_path = tmp_path / "tasks"
    tasks_path.mkdir()

    task_path = tasks_path / "task-42.md"
    task_path.write_text(
        "Task content",
        encoding="utf-8",
    )

    monkeypatch.setattr(
        run_module,
        "parse_task_id",
        Mock(return_value="task-42"),
    )
    monkeypatch.setattr(
        run_module,
        "parse_task_goal",
        Mock(return_value="Goal"),
    )
    monkeypatch.setattr(
        run_module,
        "parse_participants",
        Mock(return_value=[]),
    )
    monkeypatch.setattr(
        run_module,
        "parse_sequence_language",
        Mock(return_value=None),
    )
    monkeypatch.setattr(
        run_module,
        "parse_sequence_code",
        Mock(return_value=None),
    )
    monkeypatch.setattr(
        run_module,
        "parse_gherkin_scenarios",
        Mock(return_value=[]),
    )

    result = run_module.RunTaskFactory().create_inputs(
        create_args(
            root=str(tmp_path),
            task_id="task-42",
        ),
    )

    assert result["constitution"] == "Constitution content"
    assert result["task"] == {
        "id": "task-42",
        "goal": "Goal",
    }
