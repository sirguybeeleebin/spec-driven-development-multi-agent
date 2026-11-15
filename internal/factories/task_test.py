from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
import yaml

import internal.factories.task as task_factory
from internal.commands import (
    TaskCancelCommand,
    TaskListCommand,
    TaskRunCommand,
)
from internal.models import Tools


@pytest.fixture
def factory_request(tmp_path):
    return {
        "root": str(tmp_path),
        "args": {
            "task_id": "task-1",
        },
    }


@pytest.fixture
def queue():
    return MagicMock()


def write_project_files(root: Path) -> dict:
    provider = {
        "base_url": "https://example.com/v1",
        "api_key": "test-api-key",
        "model": "test-model",
        "temperature": 0.2,
    }

    config = {
        "researcher": {
            "provider": provider,
            "tools": [Tools.READ.value, Tools.BASH.value],
            "max_iterations": 2,
        },
        "implementer": {
            "provider": provider,
            "tools": [
                Tools.READ.value,
                Tools.APPEND.value,
                Tools.PATCH.value,
                Tools.LOAD_SKILL.value,
            ],
            "max_iterations": 3,
        },
        "tester": {
            "provider": provider,
            "tools": [
                Tools.READ.value,
                Tools.APPEND.value,
                Tools.BASH.value,
            ],
            "max_iterations": 4,
        },
        "fixer": {
            "provider": provider,
            "tools": [
                Tools.READ.value,
                Tools.PATCH.value,
                Tools.BASH.value,
            ],
            "max_iterations": 5,
        },
    }

    (root / "AGENT.yaml").write_text(
        yaml.safe_dump(config),
        encoding="utf-8",
    )
    (root / "AGENT.md").write_text(
        "Project constitution",
        encoding="utf-8",
    )

    tasks_dir = root / "tasks"
    tasks_dir.mkdir()

    (tasks_dir / "task-1.md").write_text(
        "# Task\n\nTask description",
        encoding="utf-8",
    )

    return config


@pytest.mark.parametrize(
    ("factory_class", "command_class"),
    [
        (task_factory.TaskCancelFactory, TaskCancelCommand),
        (task_factory.TaskListFactory, TaskListCommand),
    ],
)
def test_simple_factory_creates_command(
    factory_class,
    command_class,
    factory_request,
    queue,
    monkeypatch,
):
    repository = MagicMock()
    repository_class = MagicMock(return_value=repository)

    monkeypatch.setattr(
        task_factory,
        "TaskRepository",
        repository_class,
    )

    command, args = factory_class().create(factory_request, queue)

    assert isinstance(command, command_class)
    assert command.repository is repository
    assert args is factory_request["args"]

    repository_class.assert_called_once_with(
        root=Path(factory_request["root"]),
    )


def patch_task_parsers(monkeypatch):
    parser_results = {
        "parse_goal": "Implement checkout",
        "parse_participants": ["participant"],
        "parse_participant_fqn": "checkout.CheckoutService",
        "parse_participant_type": "class",
        "parse_participant_description": "Checkout service",
        "parse_participant_steps": ["Create checkout"],
        "parse_participant_returns": ["Checkout"],
        "parse_participant_interface_language": "python",
        "parse_participant_interface_code": "class CheckoutService: ...",
        "parse_sequence_language": "mermaid",
        "parse_sequence_code": "sequenceDiagram",
        "parse_gherkin_scenarios": ["scenario"],
        "parse_gherkin_scenario": "Successful checkout",
        "parse_gherkin_fqns": ["checkout.CheckoutService"],
        "parse_gherkin_given": ["A cart exists"],
        "parse_gherkin_when": ["Checkout is requested"],
        "parse_gherkin_then": ["An order is created"],
    }

    for parser_name, result in parser_results.items():
        monkeypatch.setattr(
            task_factory,
            parser_name,
            MagicMock(return_value=result),
        )

    return parser_results


def patch_task_run_dependencies(monkeypatch):
    clients = [
        MagicMock(name="researcher_client"),
        MagicMock(name="implementer_client"),
        MagicMock(name="tester_client"),
        MagicMock(name="fixer_client"),
    ]

    async_openai_instances = [
        SimpleNamespace(
            chat=SimpleNamespace(completions=client),
        )
        for client in clients
    ]

    async_openai = MagicMock(side_effect=async_openai_instances)
    monkeypatch.setattr(task_factory, "AsyncOpenAI", async_openai)

    agent_class = MagicMock()
    monkeypatch.setattr(task_factory, "Agent", agent_class)

    prompt_provider_class = MagicMock(
        side_effect=lambda **kwargs: SimpleNamespace(**kwargs),
    )
    monkeypatch.setattr(
        task_factory,
        "PromptProvider",
        prompt_provider_class,
    )

    tool_classes = {}

    for name in (
        "ReadTool",
        "AppendTool",
        "PatchTool",
        "BashTool",
        "LoadSkillTool",
    ):
        tool_class = MagicMock(side_effect=lambda **kwargs: object())
        tool_classes[name] = tool_class
        monkeypatch.setattr(task_factory, name, tool_class)

    workspace_guardrail = MagicMock(
        side_effect=lambda **kwargs: object(),
    )
    bash_guardrail = MagicMock(
        side_effect=lambda: object(),
    )

    monkeypatch.setattr(
        task_factory,
        "WorkspaceGuardrail",
        workspace_guardrail,
    )
    monkeypatch.setattr(
        task_factory,
        "BashGuardrail",
        bash_guardrail,
    )

    skill_repository = MagicMock()
    skill_repository_class = MagicMock(
        return_value=skill_repository,
    )

    monkeypatch.setattr(
        task_factory,
        "SkillRepository",
        skill_repository_class,
    )

    return {
        "clients": clients,
        "async_openai": async_openai,
        "agent_class": agent_class,
        "prompt_provider_class": prompt_provider_class,
        "tool_classes": tool_classes,
        "workspace_guardrail": workspace_guardrail,
        "bash_guardrail": bash_guardrail,
        "skill_repository": skill_repository,
        "skill_repository_class": skill_repository_class,
    }


def test_task_run_factory_creates_command_and_task_context(
    factory_request,
    queue,
    monkeypatch,
):
    root = Path(factory_request["root"])
    config = write_project_files(root)
    parser_results = patch_task_parsers(monkeypatch)

    dependencies = patch_task_run_dependencies(monkeypatch)

    command, args = task_factory.TaskRunFactory().create(
        factory_request,
        queue,
    )

    assert isinstance(command, TaskRunCommand)

    assert args == {
        "task": {
            "goal": "Implement checkout",
            "participants": [
                {
                    "fqn": "checkout.CheckoutService",
                    "type": "class",
                    "description": "Checkout service",
                    "steps": ["Create checkout"],
                    "returns": ["Checkout"],
                    "interface_language": "python",
                    "interface_code": "class CheckoutService: ...",
                },
            ],
            "sequence": {
                "language": "mermaid",
                "code": "sequenceDiagram",
            },
            "gherkins": [
                {
                    "scenario": "Successful checkout",
                    "fqns": ["checkout.CheckoutService"],
                    "given": ["A cart exists"],
                    "when": ["Checkout is requested"],
                    "then": ["An order is created"],
                },
            ],
        },
        "constitution": "Project constitution",
    }

    agent_calls = dependencies["agent_class"].call_args_list

    assert len(agent_calls) == 4
    assert dependencies["async_openai"].call_count == 4

    for call, agent_config in zip(
        agent_calls,
        (
            config["researcher"],
            config["implementer"],
            config["tester"],
            config["fixer"],
        ),
        strict=True,
    ):
        agent_kwargs = call.kwargs
        provider = agent_config["provider"]

        assert agent_kwargs["model"] == provider["model"]
        assert agent_kwargs["queue"] is queue
        assert agent_kwargs["num_iterations"] == agent_config["max_iterations"]
        assert agent_kwargs["opts"] == {
            "temperature": provider["temperature"],
        }
        assert len(agent_kwargs["response_parsers"]) == 1
        assert isinstance(
            agent_kwargs["response_parsers"][0],
            task_factory.OpenAIResponseParser,
        )

    dependencies["skill_repository_class"].assert_called_once_with(
        root=root / "skills",
    )

    for call in agent_calls:
        assert call.kwargs["skill_repository"] is dependencies["skill_repository"]

    prompt_calls = dependencies["prompt_provider_class"].call_args_list

    assert len(prompt_calls) == 4

    assert prompt_calls[0].kwargs == {
        "system": task_factory.RESEARCHER_SYSTEM,
        "user_template": task_factory.RESEARCHER_USER_TEMPLATE,
        "final": task_factory.RESEARCHER_FINAL,
    }
    assert prompt_calls[1].kwargs == {
        "system": task_factory.IMPLEMENTER_SYSTEM,
        "user_template": task_factory.IMPLEMENTER_USER_TEMPLATE,
        "final": task_factory.IMPLEMENTER_FINAL,
    }
    assert prompt_calls[2].kwargs == {
        "system": task_factory.TESTER_SYSTEM,
        "user_template": task_factory.TESTER_USER_TEMPLATE,
        "final": task_factory.TESTER_FINAL,
    }
    assert prompt_calls[3].kwargs == {
        "system": task_factory.FIXER_SYSTEM,
        "user_template": task_factory.FIXER_USER_TEMPLATE,
        "final": task_factory.FIXER_FINAL,
    }

    for parser_name in parser_results:
        getattr(task_factory, parser_name).assert_called_once()


def test_task_run_factory_creates_agents_with_configured_tools(
    factory_request,
    queue,
    monkeypatch,
):
    root = Path(factory_request["root"])
    config = write_project_files(root)

    patch_task_parsers(monkeypatch)
    dependencies = patch_task_run_dependencies(monkeypatch)

    task_factory.TaskRunFactory().create(factory_request, queue)

    agent_calls = dependencies["agent_class"].call_args_list

    assert len(agent_calls) == 4

    researcher, implementer, tester, fixer = [call.kwargs for call in agent_calls]

    assert len(researcher["tools"]) == len(config["researcher"]["tools"])
    assert len(implementer["tools"]) == len(config["implementer"]["tools"])
    assert len(tester["tools"]) == len(config["tester"]["tools"])
    assert len(fixer["tools"]) == len(config["fixer"]["tools"])

    assert researcher["guardrails"]
    assert implementer["guardrails"]
    assert tester["guardrails"]
    assert fixer["guardrails"]

    assert dependencies["tool_classes"]["ReadTool"].call_count == 4
    assert dependencies["tool_classes"]["AppendTool"].call_count == 2
    assert dependencies["tool_classes"]["PatchTool"].call_count == 2
    assert dependencies["tool_classes"]["BashTool"].call_count == 3
    assert dependencies["tool_classes"]["LoadSkillTool"].call_count == 3

    assert dependencies["workspace_guardrail"].call_count == 8
    assert dependencies["bash_guardrail"].call_count == 3


def test_task_run_factory_uses_provider_options(
    factory_request,
    queue,
    monkeypatch,
):
    root = Path(factory_request["root"])
    config = write_project_files(root)

    config["researcher"]["provider"].update(
        {
            "max_tokens": 2048,
            "top_p": 0.8,
        },
    )

    (root / "AGENT.yaml").write_text(
        yaml.safe_dump(config),
        encoding="utf-8",
    )

    patch_task_parsers(monkeypatch)
    dependencies = patch_task_run_dependencies(monkeypatch)

    task_factory.TaskRunFactory().create(factory_request, queue)

    researcher = dependencies["agent_class"].call_args_list[0].kwargs

    assert researcher["opts"] == {
        "temperature": 0.2,
        "max_tokens": 2048,
        "top_p": 0.8,
    }


def test_task_run_factory_reads_task_by_task_id(
    factory_request,
    queue,
    monkeypatch,
):
    root = Path(factory_request["root"])
    write_project_files(root)

    patch_task_parsers(monkeypatch)
    patch_task_run_dependencies(monkeypatch)

    task_factory.TaskRunFactory().create(factory_request, queue)

    assert (root / "tasks" / "task-1.md").read_text(
        encoding="utf-8",
    ) == "# Task\n\nTask description"


def test_task_run_factory_passes_provider_connection_settings(
    factory_request,
    queue,
    monkeypatch,
):
    root = Path(factory_request["root"])
    config = write_project_files(root)

    patch_task_parsers(monkeypatch)
    dependencies = patch_task_run_dependencies(monkeypatch)

    task_factory.TaskRunFactory().create(factory_request, queue)

    assert dependencies["async_openai"].call_count == 4

    for call in dependencies["async_openai"].call_args_list:
        assert call.kwargs == {
            "base_url": config["researcher"]["provider"]["base_url"],
            "api_key": config["researcher"]["provider"]["api_key"],
        }
