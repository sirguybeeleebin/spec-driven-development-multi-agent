from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

import factories.system_design as system_design
from models import Tools


@pytest.fixture
def ctx(tmp_path: Path) -> SimpleNamespace:
    return SimpleNamespace(
        root=tmp_path,
        args={"component_id": "component-1"},
        queue=Mock(),
    )


@pytest.fixture
def repository(monkeypatch: pytest.MonkeyPatch) -> Mock:
    repository = Mock()
    factory = Mock(return_value=repository)

    monkeypatch.setattr(
        system_design,
        "SpecificationRepository",
        factory,
    )

    return repository


@pytest.mark.parametrize(
    ("factory_name", "command_name"),
    [
        (
            "make_system_design_get_state_command",
            "SystemDesignGetStateCommand",
        ),
        (
            "make_system_design_get_component_command",
            "SystemDesignGetComponentCommand",
        ),
        (
            "make_system_design_get_parent_component_command",
            "SystemDesignGetParentComponentCommand",
        ),
        (
            "make_system_design_add_component_command",
            "SystemDesignAddComponentCommand",
        ),
        (
            "make_system_design_delete_component_command",
            "SystemDesignDeleteComponentCommand",
        ),
        (
            "make_system_design_update_component_command",
            "SystemDesignUpdateComponentCommand",
        ),
        (
            "make_system_design_approve_component_command",
            "SystemDesignApproveComponentCommand",
        ),
        (
            "make_system_design_save_command",
            "SystemDesignSaveCommand",
        ),
    ],
)
def test_repository_command_factories(
    ctx: SimpleNamespace,
    repository: Mock,
    monkeypatch: pytest.MonkeyPatch,
    factory_name: str,
    command_name: str,
) -> None:
    command = Mock()
    command_factory = Mock(return_value=command)

    monkeypatch.setattr(
        system_design,
        command_name,
        command_factory,
    )

    factory = getattr(system_design, factory_name)

    result, args = factory(ctx)

    system_design.SpecificationRepository.assert_called_once_with(
        root=ctx.root,
    )
    command_factory.assert_called_once_with(
        repository=repository,
    )

    assert result is command
    assert args is ctx.args


def test_make_system_design_preview_command(
    ctx: SimpleNamespace,
    repository: Mock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    command = Mock()
    command_factory = Mock(return_value=command)
    composer = Mock()

    monkeypatch.setattr(
        system_design,
        "SystemDesignPreviewCommand",
        command_factory,
    )
    monkeypatch.setattr(
        system_design,
        "Composer",
        Mock(return_value=composer),
    )

    result, args = system_design.make_system_design_preview_command(ctx)

    system_design.SpecificationRepository.assert_called_once_with(
        root=ctx.root,
    )
    command_factory.assert_called_once_with(
        repository=repository,
        composer=composer,
    )

    assert result is command
    assert args is ctx.args


def test_make_system_design_send_message_command(
    ctx: SimpleNamespace,
    repository: Mock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    provider = {
        "base_url": "https://example.com/v1",
        "api_key": "test-key",
        "model": "test-model",
        "temperature": 0.2,
    }
    selected_tools = [
        Tools.READ,
        Tools.BASH,
        Tools.LOAD_SKILL,
    ]

    config = {
        "agents": {
            "system_designer": {
                "provider": provider,
                "tools": [tool.value for tool in selected_tools],
                "max_iterations": 5,
            },
        },
    }

    (ctx.root / "AGENT.yaml").write_text(
        "agents: {}",
        encoding="utf-8",
    )

    monkeypatch.setattr(
        system_design.yaml,
        "safe_load",
        Mock(return_value=config),
    )

    openai_client = Mock()
    monkeypatch.setattr(
        system_design,
        "AsyncOpenAI",
        Mock(return_value=openai_client),
    )

    llm_client = Mock()
    llm_factory = Mock(return_value=llm_client)
    monkeypatch.setattr(system_design, "LLMClient", llm_factory)

    agent = Mock()
    agent_factory = Mock(return_value=agent)
    monkeypatch.setattr(system_design, "Agent", agent_factory)

    prompt_provider = Mock()
    prompt_factory = Mock(return_value=prompt_provider)
    monkeypatch.setattr(
        system_design,
        "PromptProvider",
        prompt_factory,
    )

    skill_repository = Mock()
    skill_repository_factory = Mock(return_value=skill_repository)
    monkeypatch.setattr(
        system_design,
        "SkillRepository",
        skill_repository_factory,
    )

    tool_instances = {
        Tools.READ: Mock(),
        Tools.BASH: Mock(),
        Tools.LOAD_SKILL: Mock(),
    }
    tool_factories = {
        Tools.READ: Mock(return_value=tool_instances[Tools.READ]),
        Tools.BASH: Mock(return_value=tool_instances[Tools.BASH]),
        Tools.LOAD_SKILL: Mock(return_value=tool_instances[Tools.LOAD_SKILL]),
    }

    monkeypatch.setattr(
        system_design,
        "ReadTool",
        tool_factories[Tools.READ],
    )
    monkeypatch.setattr(
        system_design,
        "BashTool",
        tool_factories[Tools.BASH],
    )
    monkeypatch.setattr(
        system_design,
        "LoadSkillTool",
        tool_factories[Tools.LOAD_SKILL],
    )

    workspace_guardrail = Mock()
    bash_guardrail = Mock()

    monkeypatch.setattr(
        system_design,
        "WorkspaceGuardrail",
        Mock(return_value=workspace_guardrail),
    )
    monkeypatch.setattr(
        system_design,
        "BashGuardrail",
        Mock(return_value=bash_guardrail),
    )

    openai_parser = Mock()
    qwen_parser = Mock()

    monkeypatch.setattr(
        system_design,
        "OpenAIResponseParser",
        Mock(return_value=openai_parser),
    )
    monkeypatch.setattr(
        system_design,
        "QwenResponseParser",
        Mock(return_value=qwen_parser),
    )

    command = Mock()
    command_factory = Mock(return_value=command)
    monkeypatch.setattr(
        system_design,
        "SystemDesignSendMessageCommand",
        command_factory,
    )

    result, args = system_design.make_system_design_send_message_command(ctx)

    system_design.yaml.safe_load.assert_called_once()
    system_design.AsyncOpenAI.assert_called_once_with(
        base_url=provider["base_url"],
        api_key=provider["api_key"],
    )
    llm_factory.assert_called_once_with(
        client=openai_client.chat.completions,
        model=provider["model"],
        opts={"temperature": 0.2},
    )

    prompt_factory.assert_called_once_with(
        system=system_design.SPECIFICATOR_SYSTEM,
        user_template=system_design.SPECIFICATOR_USER_TEMPLATE,
        final=system_design.SPECIFICATOR_FINAL,
    )

    skill_repository_factory.assert_called_once_with(
        root=ctx.root,
    )

    tool_factories[Tools.READ].assert_called_once_with(root=ctx.root)
    tool_factories[Tools.BASH].assert_called_once_with(root=ctx.root)
    tool_factories[Tools.LOAD_SKILL].assert_called_once_with(
        repository=skill_repository,
    )

    agent_factory.assert_called_once_with(
        llm_client=llm_client,
        queue=ctx.queue,
        prompt_provider=prompt_provider,
        skill_repository=skill_repository,
        tools=[
            tool_instances[Tools.READ],
            tool_instances[Tools.BASH],
            tool_instances[Tools.LOAD_SKILL],
        ],
        guardrails=[
            workspace_guardrail,
            bash_guardrail,
        ],
        response_parsers=[
            openai_parser,
            qwen_parser,
        ],
        num_iterations=5,
    )

    command_factory.assert_called_once_with(
        repository=repository,
        agent=agent,
    )

    assert result is command
    assert args is ctx.args
