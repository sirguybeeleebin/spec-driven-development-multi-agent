from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
import yaml

import internal.factories.workflow as workflow_factory
from internal.commands import (
    WorkflowCancelCommand,
    WorkflowListCommand,
    WorkflowRunCommand,
)
from internal.models import Tools


@pytest.fixture
def factory_request(tmp_path):
    return {
        "root": str(tmp_path),
        "args": {
            "workflow_id": "workflow-1",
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
            "tools": [
                Tools.READ.value,
                Tools.BASH.value,
            ],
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
                Tools.APPEND.value,
                Tools.LOAD_SKILL.value,
                Tools.BASH.value,
                Tools.READ.value,
            ],
            "max_iterations": 4,
        },
        "fixer": {
            "provider": provider,
            "tools": [
                Tools.BASH.value,
                Tools.READ.value,
                Tools.PATCH.value,
                Tools.LOAD_SKILL.value,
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

    workflows_dir = root / "workflows"
    workflows_dir.mkdir()

    (workflows_dir / "workflow-1.md").write_text(
        "# Workflow",
        encoding="utf-8",
    )

    tasks_dir = root / "tasks"
    tasks_dir.mkdir()

    (tasks_dir / "task-1.md").write_text(
        "# Task 1",
        encoding="utf-8",
    )

    (tasks_dir / "task-2.md").write_text(
        "# Task 2",
        encoding="utf-8",
    )

    return config


def patch_workflow_parsers(monkeypatch):
    parser_results = {
        "parse_nodes": ["task-1", "task-2"],
        "parse_edges": [("task-1", "task-2")],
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
            workflow_factory,
            parser_name,
            MagicMock(return_value=result),
        )

    return parser_results


def patch_workflow_run_dependencies(monkeypatch):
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
    monkeypatch.setattr(
        workflow_factory,
        "AsyncOpenAI",
        async_openai,
    )

    agent_class = MagicMock()
    monkeypatch.setattr(
        workflow_factory,
        "Agent",
        agent_class,
    )

    prompt_provider_class = MagicMock(
        side_effect=lambda **kwargs: SimpleNamespace(**kwargs),
    )
    monkeypatch.setattr(
        workflow_factory,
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
        tool_class = MagicMock(
            side_effect=lambda **kwargs: object(),
        )
        tool_classes[name] = tool_class
        monkeypatch.setattr(
            workflow_factory,
            name,
            tool_class,
        )

    workspace_guardrail = MagicMock(
        side_effect=lambda **kwargs: object(),
    )
    bash_guardrail = MagicMock(
        side_effect=lambda: object(),
    )

    monkeypatch.setattr(
        workflow_factory,
        "WorkspaceGuardrail",
        workspace_guardrail,
    )
    monkeypatch.setattr(
        workflow_factory,
        "BashGuardrail",
        bash_guardrail,
    )

    skill_repository = MagicMock()
    skill_repository_class = MagicMock(
        return_value=skill_repository,
    )

    monkeypatch.setattr(
        workflow_factory,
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


@pytest.mark.parametrize(
    ("factory_class", "command_class"),
    [
        (
            workflow_factory.WorkflowCancelFactory,
            WorkflowCancelCommand,
        ),
        (
            workflow_factory.WorkflowListFactory,
            WorkflowListCommand,
        ),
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
    repository_class = MagicMock(
        return_value=repository,
    )

    monkeypatch.setattr(
        workflow_factory,
        "WorkflowRepository",
        repository_class,
    )

    command, args = factory_class().create(
        factory_request,
        queue,
    )

    assert isinstance(command, command_class)
    assert command.repository is repository
    assert args is factory_request["args"]

    repository_class.assert_called_once_with(
        root=Path(factory_request["root"]),
    )


def test_workflow_run_factory_creates_command_and_workflow_context(
    factory_request,
    queue,
    monkeypatch,
):
    root = Path(factory_request["root"])
    write_project_files(root)

    parser_results = patch_workflow_parsers(monkeypatch)
    patch_workflow_run_dependencies(monkeypatch)

    command, args = workflow_factory.WorkflowRunFactory().create(
        factory_request,
        queue,
    )

    assert isinstance(command, WorkflowRunCommand)

    expected_task = {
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
    }

    assert args == {
        "tasks": {
            "task-1": expected_task,
            "task-2": expected_task,
        },
        "graph": {
            "nodes": [
                {"task_id": "task-1"},
                {"task_id": "task-2"},
            ],
            "edges": [
                {
                    "source": "task-1",
                    "target": "task-2",
                },
            ],
        },
        "constitution": "Project constitution",
    }

    workflow_factory.parse_nodes.assert_called_once_with(
        "# Workflow",
    )
    workflow_factory.parse_edges.assert_called_once_with(
        "# Workflow",
    )

    for parser_name in parser_results:
        parser = getattr(workflow_factory, parser_name)

        if parser_name in {
            "parse_nodes",
            "parse_edges",
        }:
            continue

        assert parser.call_count == 2


def test_workflow_run_factory_creates_agents_with_configured_tools(
    factory_request,
    queue,
    monkeypatch,
):
    root = Path(factory_request["root"])
    config = write_project_files(root)

    patch_workflow_parsers(monkeypatch)
    dependencies = patch_workflow_run_dependencies(monkeypatch)

    workflow_factory.WorkflowRunFactory().create(
        factory_request,
        queue,
    )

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
    assert fixer["guardrails"] == []

    assert dependencies["tool_classes"]["ReadTool"].call_count == 4
    assert dependencies["tool_classes"]["AppendTool"].call_count == 2
    assert dependencies["tool_classes"]["PatchTool"].call_count == 2
    assert dependencies["tool_classes"]["BashTool"].call_count == 3
    assert dependencies["tool_classes"]["LoadSkillTool"].call_count == 3

    assert dependencies["workspace_guardrail"].call_count == 7
    assert dependencies["bash_guardrail"].call_count == 6


def test_workflow_run_factory_uses_agent_configuration(
    factory_request,
    queue,
    monkeypatch,
):
    root = Path(factory_request["root"])
    config = write_project_files(root)

    patch_workflow_parsers(monkeypatch)
    dependencies = patch_workflow_run_dependencies(monkeypatch)

    workflow_factory.WorkflowRunFactory().create(
        factory_request,
        queue,
    )

    agent_calls = dependencies["agent_class"].call_args_list

    assert len(agent_calls) == 4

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
            workflow_factory.OpenAIResponseParser,
        )


def test_workflow_run_factory_uses_prompt_providers(
    factory_request,
    queue,
    monkeypatch,
):
    root = Path(factory_request["root"])
    write_project_files(root)

    patch_workflow_parsers(monkeypatch)
    dependencies = patch_workflow_run_dependencies(monkeypatch)

    workflow_factory.WorkflowRunFactory().create(
        factory_request,
        queue,
    )

    prompt_calls = dependencies["prompt_provider_class"].call_args_list

    assert len(prompt_calls) == 4

    assert prompt_calls[0].kwargs == {
        "system": workflow_factory.RESEARCHER_SYSTEM,
        "user_template": workflow_factory.RESEARCHER_USER_TEMPLATE,
        "final": workflow_factory.RESEARCHER_FINAL,
    }

    assert prompt_calls[1].kwargs == {
        "system": workflow_factory.IMPLEMENTER_SYSTEM,
        "user_template": workflow_factory.IMPLEMENTER_USER_TEMPLATE,
        "final": workflow_factory.IMPLEMENTER_FINAL,
    }

    assert prompt_calls[2].kwargs == {
        "system": workflow_factory.TESTER_SYSTEM,
        "user_template": workflow_factory.TESTER_USER_TEMPLATE,
        "final": workflow_factory.TESTER_FINAL,
    }

    assert prompt_calls[3].kwargs == {
        "system": workflow_factory.FIXER_SYSTEM,
        "user_template": workflow_factory.FIXER_USER_TEMPLATE,
        "final": workflow_factory.FIXER_FINAL,
    }


def test_workflow_run_factory_uses_shared_skill_repository(
    factory_request,
    queue,
    monkeypatch,
):
    root = Path(factory_request["root"])
    write_project_files(root)

    patch_workflow_parsers(monkeypatch)
    dependencies = patch_workflow_run_dependencies(monkeypatch)

    workflow_factory.WorkflowRunFactory().create(
        factory_request,
        queue,
    )

    dependencies["skill_repository_class"].assert_called_once_with(
        root=root / "skills",
    )

    for call in dependencies["agent_class"].call_args_list:
        assert call.kwargs["skill_repository"] is dependencies["skill_repository"]


def test_workflow_run_factory_uses_provider_options(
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

    patch_workflow_parsers(monkeypatch)
    dependencies = patch_workflow_run_dependencies(monkeypatch)

    workflow_factory.WorkflowRunFactory().create(
        factory_request,
        queue,
    )

    researcher = dependencies["agent_class"].call_args_list[0].kwargs

    assert researcher["opts"] == {
        "temperature": 0.2,
        "max_tokens": 2048,
        "top_p": 0.8,
    }


def test_workflow_run_factory_reads_all_tasks_from_workflow(
    factory_request,
    queue,
    monkeypatch,
):
    root = Path(factory_request["root"])
    write_project_files(root)

    patch_workflow_parsers(monkeypatch)
    patch_workflow_run_dependencies(monkeypatch)

    workflow_factory.WorkflowRunFactory().create(
        factory_request,
        queue,
    )

    assert (root / "tasks" / "task-1.md").read_text(
        encoding="utf-8",
    ) == "# Task 1"

    assert (root / "tasks" / "task-2.md").read_text(
        encoding="utf-8",
    ) == "# Task 2"


def test_workflow_run_factory_passes_provider_connection_settings(
    factory_request,
    queue,
    monkeypatch,
):
    root = Path(factory_request["root"])
    config = write_project_files(root)

    patch_workflow_parsers(monkeypatch)
    dependencies = patch_workflow_run_dependencies(monkeypatch)

    workflow_factory.WorkflowRunFactory().create(
        factory_request,
        queue,
    )

    assert dependencies["async_openai"].call_count == 4

    for call in dependencies["async_openai"].call_args_list:
        assert call.kwargs == {
            "base_url": config["researcher"]["provider"]["base_url"],
            "api_key": config["researcher"]["provider"]["api_key"],
        }
