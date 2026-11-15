from __future__ import annotations

from pathlib import Path
from unittest.mock import Mock

import pytest
import yaml

import internal.factories.build as build_module
from internal.models import Agents, Tools


def create_args(**kwargs: str) -> dict:
    return kwargs


@pytest.mark.parametrize(
    ("factory_class", "args", "expected"),
    [
        (
            build_module.AddItemFactory,
            {
                "task_id": "task-1",
                "section": "participants",
            },
            {
                "task_id": "task-1",
                "section": "participants",
            },
        ),
        (
            build_module.ApproveItemFactory,
            {
                "task_id": "task-1",
                "item_id": "item-1",
            },
            {
                "task_id": "task-1",
                "item_id": "item-1",
            },
        ),
        (
            build_module.ApproveSectionFactory,
            {
                "task_id": "task-1",
                "section": "participants",
            },
            {
                "task_id": "task-1",
                "section": "participants",
            },
        ),
        (
            build_module.BuildFactory,
            {"task_id": "task-1"},
            {"task_id": "task-1"},
        ),
        (
            build_module.GetStateFactory,
            {"task_id": "task-1"},
            {"task_id": "task-1"},
        ),
        (
            build_module.MessageFactory,
            {
                "task_id": "task-1",
                "section": "participants",
                "message": "Add another participant",
            },
            {
                "task_id": "task-1",
                "section": "participants",
                "message": "Add another participant",
            },
        ),
        (
            build_module.SelectItemFactory,
            {
                "task_id": "task-1",
                "item_id": "item-1",
            },
            {
                "task_id": "task-1",
                "item_id": "item-1",
            },
        ),
        (
            build_module.PreviewFactory,
            {"task_id": "task-1"},
            {"task_id": "task-1"},
        ),
        (
            build_module.SaveFactory,
            {"task_id": "task-1"},
            {"task_id": "task-1"},
        ),
    ],
)
def test_create_inputs(
    factory_class: type,
    args: dict,
    expected: dict,
) -> None:
    factory = factory_class()

    assert factory.create_inputs(args) == expected


@pytest.mark.parametrize(
    ("factory_class", "command_name", "repository_names"),
    [
        (
            build_module.AddItemFactory,
            "AddItemCommand",
            ["TaskSectionRepository"],
        ),
        (
            build_module.ApproveItemFactory,
            "ApproveItemCommand",
            ["TaskSectionRepository"],
        ),
        (
            build_module.ApproveSectionFactory,
            "ApproveSectionCommand",
            ["TaskSectionRepository"],
        ),
        (
            build_module.BuildFactory,
            "BuildCommand",
            ["TaskSectionRepository"],
        ),
        (
            build_module.GetStateFactory,
            "GetStateCommand",
            ["TaskSectionRepository"],
        ),
        (
            build_module.SelectItemFactory,
            "SelectItemCommand",
            ["TaskSectionRepository"],
        ),
        (
            build_module.PreviewFactory,
            "PreviewCommand",
            ["TaskSectionRepository"],
        ),
        (
            build_module.SaveFactory,
            "SaveCommand",
            ["TaskSectionRepository", "TaskRepository"],
        ),
    ],
)
def test_create_components(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    factory_class: type,
    command_name: str,
    repository_names: list[str],
) -> None:
    writer = Mock()
    args = create_args(root=str(tmp_path))

    command = Mock()
    command_constructor = Mock(return_value=command)

    monkeypatch.setattr(
        build_module,
        command_name,
        command_constructor,
    )

    repositories = {}

    for repository_name in repository_names:
        repository = Mock()
        repository_constructor = Mock(return_value=repository)

        monkeypatch.setattr(
            build_module,
            repository_name,
            repository_constructor,
        )

        repositories[repository_name] = (
            repository,
            repository_constructor,
        )

    factory = factory_class()

    result = factory.create_components(args, writer)

    assert result is command

    for _, repository_constructor in repositories.values():
        repository_constructor.assert_called_once_with(
            root=tmp_path,
        )

    expected_kwargs = {
        "repository": repositories["TaskSectionRepository"][0],
        "writer": writer,
    }

    if "TaskRepository" in repositories:
        expected_kwargs["task_repository"] = repositories["TaskRepository"][0]

    command_constructor.assert_called_once_with(**expected_kwargs)


def create_agent_config(
    tools: list[str | Tools] | None = None,
) -> dict:
    return {
        "agents": {
            Agents.TASK_BUILDER.value: {
                "provider": {
                    "base_url": "http://localhost:8000/v1",
                    "api_key": "test-key",
                    "model": "test-model",
                    "temperature": 0.2,
                    "max_tokens": 2048,
                },
                "tools": [tool.value if isinstance(tool, Tools) else tool for tool in (tools or [])],
                "max_iterations": 5,
            },
        },
    }


def write_agent_config(
    root: Path,
    config: dict,
) -> None:
    (root / "AGENT.yaml").write_text(
        yaml.safe_dump(config, sort_keys=False),
        encoding="utf-8",
    )


def test_message_factory_creates_message_command(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write_agent_config(
        tmp_path,
        create_agent_config(),
    )

    writer = Mock()
    client = Mock()
    client.chat.completions = Mock()

    openai_constructor = Mock(return_value=client)
    agent = Mock()
    agent_constructor = Mock(return_value=agent)
    skill_repository = Mock()
    skill_repository_constructor = Mock(return_value=skill_repository)
    task_section_repository = Mock()
    task_section_repository_constructor = Mock(
        return_value=task_section_repository,
    )
    command = Mock()
    command_constructor = Mock(return_value=command)

    monkeypatch.setattr(
        build_module,
        "AsyncOpenAI",
        openai_constructor,
    )
    monkeypatch.setattr(
        build_module,
        "Agent",
        agent_constructor,
    )
    monkeypatch.setattr(
        build_module,
        "SkillRepository",
        skill_repository_constructor,
    )
    monkeypatch.setattr(
        build_module,
        "TaskSectionRepository",
        task_section_repository_constructor,
    )
    monkeypatch.setattr(
        build_module,
        "MessageCommand",
        command_constructor,
    )

    factory = build_module.MessageFactory()

    result = factory.create_components(
        create_args(root=str(tmp_path)),
        writer,
    )

    assert result is command

    openai_constructor.assert_called_once_with(
        base_url="http://localhost:8000/v1",
        api_key="test-key",
    )

    skill_repository_constructor.assert_called_once_with(
        root=tmp_path,
    )

    task_section_repository_constructor.assert_called_once_with(
        root=tmp_path,
    )

    agent_constructor.assert_called_once()

    agent_kwargs = agent_constructor.call_args.kwargs

    assert agent_kwargs["client"] == client.chat.completions
    assert agent_kwargs["model"] == "test-model"
    assert agent_kwargs["opts"] == {
        "temperature": 0.2,
        "max_tokens": 2048,
    }
    assert agent_kwargs["tools"] == []
    assert agent_kwargs["guardrails"] == []
    assert agent_kwargs["skill_loader"] is skill_repository
    assert agent_kwargs["writer"] is writer
    assert agent_kwargs["num_iterations"] == 5

    command_constructor.assert_called_once_with(
        repository=task_section_repository,
        agent=agent,
        writer=writer,
    )


@pytest.mark.parametrize(
    ("tool_name", "expected_tool", "expected_guardrail"),
    [
        (Tools.BASH, "BashTool", "BashGuardrail"),
        (Tools.READ, "ReadTool", "WorkspaceGuardrail"),
        (Tools.PATCH, "PatchTool", "WorkspaceGuardrail"),
        (Tools.APPEND, "AppendTool", "WorkspaceGuardrail"),
    ],
)
def test_message_factory_creates_configured_tool_and_guardrail(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    tool_name: Tools,
    expected_tool: str,
    expected_guardrail: str,
) -> None:
    write_agent_config(
        tmp_path,
        create_agent_config([tool_name]),
    )

    writer = Mock()
    client = Mock()
    agent = Mock()
    repository = Mock()
    tool = Mock()
    guardrail = Mock()

    monkeypatch.setattr(
        build_module,
        "AsyncOpenAI",
        Mock(return_value=client),
    )
    agent_constructor = Mock(return_value=agent)
    monkeypatch.setattr(
        build_module,
        "Agent",
        agent_constructor,
    )
    monkeypatch.setattr(
        build_module,
        "SkillRepository",
        Mock(return_value=repository),
    )
    monkeypatch.setattr(
        build_module,
        "TaskSectionRepository",
        Mock(return_value=Mock()),
    )
    monkeypatch.setattr(
        build_module,
        "MessageCommand",
        Mock(),
    )
    monkeypatch.setattr(
        build_module,
        expected_tool,
        Mock(return_value=tool),
    )
    monkeypatch.setattr(
        build_module,
        expected_guardrail,
        Mock(return_value=guardrail),
    )

    build_module.MessageFactory().create_components(
        create_args(root=str(tmp_path)),
        writer,
    )

    agent_kwargs = agent_constructor.call_args.kwargs

    assert agent_kwargs["tools"] == [tool]
    assert agent_kwargs["guardrails"] == [guardrail]


def test_message_factory_creates_load_skill_tool_without_guardrail(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write_agent_config(
        tmp_path,
        create_agent_config([Tools.LOAD_SKILL]),
    )

    client = Mock()
    agent = Mock()
    repository = Mock()
    tool = Mock()

    monkeypatch.setattr(
        build_module,
        "AsyncOpenAI",
        Mock(return_value=client),
    )
    agent_constructor = Mock(return_value=agent)
    monkeypatch.setattr(
        build_module,
        "Agent",
        agent_constructor,
    )
    monkeypatch.setattr(
        build_module,
        "SkillRepository",
        Mock(return_value=repository),
    )
    monkeypatch.setattr(
        build_module,
        "TaskSectionRepository",
        Mock(return_value=Mock()),
    )
    monkeypatch.setattr(
        build_module,
        "MessageCommand",
        Mock(),
    )
    load_skill_constructor = Mock(return_value=tool)
    monkeypatch.setattr(
        build_module,
        "LoadSkillTool",
        load_skill_constructor,
    )

    build_module.MessageFactory().create_components(
        create_args(root=str(tmp_path)),
        Mock(),
    )

    load_skill_constructor.assert_called_once_with(
        loader=repository,
    )

    agent_kwargs = agent_constructor.call_args.kwargs

    assert agent_kwargs["tools"] == [tool]
    assert agent_kwargs["guardrails"] == []


def test_message_factory_creates_all_configured_tools(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    configured_tools = [
        Tools.BASH,
        Tools.READ,
        Tools.PATCH,
        Tools.APPEND,
        Tools.LOAD_SKILL,
    ]

    write_agent_config(
        tmp_path,
        create_agent_config(configured_tools),
    )

    client = Mock()
    repository = Mock()

    tools = {
        "BashTool": Mock(),
        "ReadTool": Mock(),
        "PatchTool": Mock(),
        "AppendTool": Mock(),
        "LoadSkillTool": Mock(),
    }

    guardrails = {
        "BashGuardrail": Mock(),
        "WorkspaceGuardrail": Mock(),
    }

    monkeypatch.setattr(
        build_module,
        "AsyncOpenAI",
        Mock(return_value=client),
    )
    agent_constructor = Mock()
    monkeypatch.setattr(
        build_module,
        "Agent",
        agent_constructor,
    )
    monkeypatch.setattr(
        build_module,
        "SkillRepository",
        Mock(return_value=repository),
    )
    monkeypatch.setattr(
        build_module,
        "TaskSectionRepository",
        Mock(return_value=Mock()),
    )
    monkeypatch.setattr(
        build_module,
        "MessageCommand",
        Mock(),
    )

    for name, instance in tools.items():
        monkeypatch.setattr(
            build_module,
            name,
            Mock(return_value=instance),
        )

    for name, instance in guardrails.items():
        monkeypatch.setattr(
            build_module,
            name,
            Mock(return_value=instance),
        )

    build_module.MessageFactory().create_components(
        create_args(root=str(tmp_path)),
        Mock(),
    )

    agent_kwargs = agent_constructor.call_args.kwargs

    assert agent_kwargs["tools"] == list(tools.values())
    assert agent_kwargs["guardrails"] == [
        guardrails["BashGuardrail"],
        guardrails["WorkspaceGuardrail"],
        guardrails["WorkspaceGuardrail"],
        guardrails["WorkspaceGuardrail"],
    ]


def test_message_factory_passes_response_parsers(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write_agent_config(
        tmp_path,
        create_agent_config(),
    )

    monkeypatch.setattr(
        build_module,
        "AsyncOpenAI",
        Mock(return_value=Mock()),
    )
    monkeypatch.setattr(
        build_module,
        "SkillRepository",
        Mock(return_value=Mock()),
    )
    monkeypatch.setattr(
        build_module,
        "TaskSectionRepository",
        Mock(return_value=Mock()),
    )
    monkeypatch.setattr(
        build_module,
        "MessageCommand",
        Mock(),
    )

    agent_constructor = Mock()
    monkeypatch.setattr(
        build_module,
        "Agent",
        agent_constructor,
    )

    build_module.MessageFactory().create_components(
        create_args(root=str(tmp_path)),
        Mock(),
    )

    parsers = agent_constructor.call_args.kwargs["response_parsers"]

    assert len(parsers) == 2
    assert isinstance(parsers[0], build_module.OpenAIResponseParser)
    assert isinstance(parsers[1], build_module.QwenResponseParser)


def test_message_factory_raises_when_config_is_missing(
    tmp_path: Path,
) -> None:
    factory = build_module.MessageFactory()

    with pytest.raises(FileNotFoundError):
        factory.create_components(
            create_args(root=str(tmp_path)),
            Mock(),
        )


def test_message_factory_raises_when_agent_config_is_missing(
    tmp_path: Path,
) -> None:
    (tmp_path / "AGENT.yaml").write_text(
        "agents: {}\n",
        encoding="utf-8",
    )

    factory = build_module.MessageFactory()

    with pytest.raises(KeyError):
        factory.create_components(
            create_args(root=str(tmp_path)),
            Mock(),
        )
