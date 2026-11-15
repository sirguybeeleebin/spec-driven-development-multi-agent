from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
import yaml

import internal.factories.builder as builder
from internal.commands import (
    BuilderAddItemCommand,
    BuilderApproveItemCommand,
    BuilderApproveSectionCommand,
    BuilderDeleteItemCommand,
    BuilderGetStateCommand,
    BuilderMessageCommand,
    BuilderSaveCommand,
    BuilderSelectItemCommand,
)
from internal.models import Tools


@pytest.fixture
def factory_request(tmp_path):
    return {
        "root": str(tmp_path),
        "args": {
            "task_id": "task-1",
            "section": "goal",
        },
    }


@pytest.fixture
def queue():
    return MagicMock()


def write_agent_config(
    root: Path,
    *,
    tools: list[str] | None = None,
    provider: dict | None = None,
) -> None:
    config = {
        "agents": {
            "BUILDER": {
                "provider": provider
                or {
                    "base_url": "https://example.com/v1",
                    "api_key": "test-api-key",
                    "model": "test-model",
                    "temperature": 0.2,
                },
                "max_iterations": 3,
                "tools": tools or [],
            },
        },
    }

    (root / "AGENT.yaml").write_text(
        yaml.safe_dump(config),
        encoding="utf-8",
    )


@pytest.mark.parametrize(
    ("factory_class", "command_class"),
    [
        (builder.BuilderAddItemFactory, BuilderAddItemCommand),
        (builder.BuilderApproveItemFactory, BuilderApproveItemCommand),
        (builder.BuilderApproveSectionFactory, BuilderApproveSectionCommand),
        (builder.BuilderDeleteItemFactory, BuilderDeleteItemCommand),
        (builder.BuilderGetStateFactory, BuilderGetStateCommand),
        (builder.BuilderSaveFactory, BuilderSaveCommand),
        (builder.BuilderSelectItemFactory, BuilderSelectItemCommand),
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

    monkeypatch.setattr(builder, "TaskRepository", repository_class)

    command, args = factory_class().create(factory_request, queue)

    assert isinstance(command, command_class)
    assert command.repository is repository
    assert repository_class.call_args.kwargs == {
        "root": Path(factory_request["root"]),
    }
    assert args is factory_request["args"]


def test_builder_message_factory_creates_command(
    factory_request,
    queue,
    monkeypatch,
):
    root = Path(factory_request["root"])
    write_agent_config(root)

    repository = MagicMock()
    repository_class = MagicMock(return_value=repository)

    skill_repository = MagicMock()
    skill_repository_class = MagicMock(return_value=skill_repository)

    prompt_provider = MagicMock()
    prompt_provider_class = MagicMock(return_value=prompt_provider)

    client = MagicMock()
    async_openai = MagicMock(
        return_value=SimpleNamespace(
            chat=SimpleNamespace(completions=client),
        ),
    )

    agent = MagicMock()
    agent_class = MagicMock(return_value=agent)

    monkeypatch.setattr(builder, "TaskRepository", repository_class)
    monkeypatch.setattr(builder, "SkillRepository", skill_repository_class)
    monkeypatch.setattr(builder, "PromptProvider", prompt_provider_class)
    monkeypatch.setattr(builder, "AsyncOpenAI", async_openai)
    monkeypatch.setattr(builder, "Agent", agent_class)

    command, args = builder.BuilderMessageFactory().create(
        factory_request,
        queue,
    )

    assert isinstance(command, BuilderMessageCommand)
    assert command.repository is repository
    assert command.agent is agent
    assert args is factory_request["args"]

    async_openai.assert_called_once_with(
        base_url="https://example.com/v1",
        api_key="test-api-key",
    )

    repository_class.assert_called_once_with(root=root)
    skill_repository_class.assert_called_once_with(root=root)

    prompt_provider_class.assert_called_once_with(
        system=builder.BUILDER_SYSTEM,
        user_template=builder.BUILDER_USER_TEMPLATE,
        final=builder.BUILDER_FINAL,
    )

    agent_class.assert_called_once()

    agent_kwargs = agent_class.call_args.kwargs

    assert agent_kwargs["client"] is client
    assert agent_kwargs["queue"] is queue
    assert agent_kwargs["model"] == "test-model"
    assert agent_kwargs["prompt_provider"] is prompt_provider
    assert agent_kwargs["skill_repository"] is skill_repository
    assert agent_kwargs["tools"] == []
    assert agent_kwargs["guardrails"] == []
    assert agent_kwargs["num_iterations"] == 3
    assert agent_kwargs["opts"] == {"temperature": 0.2}

    parsers = agent_kwargs["response_parsers"]
    assert len(parsers) == 2
    assert isinstance(parsers[0], builder.OpenAIResponseParser)
    assert isinstance(parsers[1], builder.QwenResponseParser)


@pytest.mark.parametrize(
    ("tool_name", "tool_class_name", "guardrail_class_name"),
    [
        (Tools.READ, "ReadTool", "WorkspaceGuardrail"),
        (Tools.APPEND, "AppendTool", "WorkspaceGuardrail"),
        (Tools.PATCH, "PatchTool", "WorkspaceGuardrail"),
        (Tools.BASH, "BashTool", "BashGuardrail"),
        (Tools.LOAD_SKILL, "LoadSkillTool", None),
    ],
)
def test_builder_message_factory_configures_tools(
    tmp_path,
    queue,
    monkeypatch,
    tool_name,
    tool_class_name,
    guardrail_class_name,
):
    write_agent_config(
        tmp_path,
        tools=[tool_name.value],
    )

    tool = MagicMock()
    tool_class = MagicMock(return_value=tool)

    monkeypatch.setattr(builder, tool_class_name, tool_class)

    if guardrail_class_name is not None:
        guardrail = MagicMock()
        guardrail_class = MagicMock(return_value=guardrail)
        monkeypatch.setattr(
            builder,
            guardrail_class_name,
            guardrail_class,
        )

    monkeypatch.setattr(
        builder,
        "TaskRepository",
        MagicMock(),
    )
    monkeypatch.setattr(
        builder,
        "SkillRepository",
        MagicMock(),
    )
    monkeypatch.setattr(
        builder,
        "PromptProvider",
        MagicMock(),
    )
    monkeypatch.setattr(
        builder,
        "AsyncOpenAI",
        MagicMock(
            return_value=SimpleNamespace(
                chat=SimpleNamespace(completions=MagicMock()),
            ),
        ),
    )

    agent_class = MagicMock()
    monkeypatch.setattr(builder, "Agent", agent_class)

    request_data = {
        "root": str(tmp_path),
        "args": {"task_id": "task-1"},
    }

    builder.BuilderMessageFactory().create(request_data, queue)

    agent_kwargs = agent_class.call_args.kwargs

    assert agent_kwargs["tools"] == [tool]

    if guardrail_class_name is None:
        assert agent_kwargs["guardrails"] == []
    else:
        assert agent_kwargs["guardrails"] == [guardrail]


def test_builder_message_factory_uses_shared_skill_repository(
    tmp_path,
    queue,
    monkeypatch,
):
    write_agent_config(
        tmp_path,
        tools=[Tools.LOAD_SKILL.value],
    )

    skill_repository = MagicMock()
    skill_repository_class = MagicMock(return_value=skill_repository)

    load_skill_tool = MagicMock()
    load_skill_tool_class = MagicMock(return_value=load_skill_tool)

    monkeypatch.setattr(
        builder,
        "SkillRepository",
        skill_repository_class,
    )
    monkeypatch.setattr(
        builder,
        "LoadSkillTool",
        load_skill_tool_class,
    )
    monkeypatch.setattr(builder, "TaskRepository", MagicMock())
    monkeypatch.setattr(builder, "PromptProvider", MagicMock())
    monkeypatch.setattr(
        builder,
        "AsyncOpenAI",
        MagicMock(
            return_value=SimpleNamespace(
                chat=SimpleNamespace(completions=MagicMock()),
            ),
        ),
    )
    monkeypatch.setattr(builder, "Agent", MagicMock())

    builder.BuilderMessageFactory().create(
        {
            "root": str(tmp_path),
            "args": {"task_id": "task-1"},
        },
        queue,
    )

    skill_repository_class.assert_called_once_with(root=tmp_path)
    load_skill_tool_class.assert_called_once_with(
        repository=skill_repository,
    )


def test_builder_message_factory_excludes_connection_options_from_opts(
    tmp_path,
    queue,
    monkeypatch,
):
    provider = {
        "base_url": "https://example.com/v1",
        "api_key": "test-api-key",
        "model": "test-model",
        "temperature": 0.4,
        "max_tokens": 2048,
    }
    write_agent_config(tmp_path, provider=provider)

    monkeypatch.setattr(builder, "TaskRepository", MagicMock())
    monkeypatch.setattr(builder, "SkillRepository", MagicMock())
    monkeypatch.setattr(builder, "PromptProvider", MagicMock())
    monkeypatch.setattr(
        builder,
        "AsyncOpenAI",
        MagicMock(
            return_value=SimpleNamespace(
                chat=SimpleNamespace(completions=MagicMock()),
            ),
        ),
    )

    agent_class = MagicMock()
    monkeypatch.setattr(builder, "Agent", agent_class)

    builder.BuilderMessageFactory().create(
        {
            "root": str(tmp_path),
            "args": {"task_id": "task-1"},
        },
        queue,
    )

    agent_kwargs = agent_class.call_args.kwargs

    assert agent_kwargs["opts"] == {
        "temperature": 0.4,
        "max_tokens": 2048,
    }
