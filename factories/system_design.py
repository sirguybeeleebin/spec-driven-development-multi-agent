from __future__ import annotations

import yaml
from openai import AsyncOpenAI

from agent import Agent
from commands import (
    SystemDesignAddComponentCommand,
    SystemDesignApproveComponentCommand,
    SystemDesignDeleteComponentCommand,
    SystemDesignGetComponentCommand,
    SystemDesignGetParentComponentCommand,
    SystemDesignGetStateCommand,
    SystemDesignPreviewCommand,
    SystemDesignSaveCommand,
    SystemDesignSendMessageCommand,
    SystemDesignUpdateComponentCommand,
)
from composer import Composer
from context import Context
from guardrails import BashGuardrail, WorkspaceGuardrail
from llm import LLMClient
from models import Tools
from promptprovider import PromptProvider
from repositories import SkillRepository, SpecificationRepository
from responseparsers import OpenAIResponseParser, QwenResponseParser
from templates import (
    SPECIFICATOR_FINAL,
    SPECIFICATOR_SYSTEM,
    SPECIFICATOR_USER_TEMPLATE,
)
from tools import AppendTool, BashTool, LoadSkillTool, PatchTool, ReadTool


def make_system_design_get_state_command(
    ctx: Context,
) -> tuple[SystemDesignGetStateCommand, dict]:
    return (
        SystemDesignGetStateCommand(
            repository=SpecificationRepository(root=ctx.root),
        ),
        ctx.args,
    )


def make_system_design_get_component_command(
    ctx: Context,
) -> tuple[SystemDesignGetComponentCommand, dict]:
    return (
        SystemDesignGetComponentCommand(
            repository=SpecificationRepository(root=ctx.root),
        ),
        ctx.args,
    )


def make_system_design_get_parent_component_command(
    ctx: Context,
) -> tuple[SystemDesignGetParentComponentCommand, dict]:
    return (
        SystemDesignGetParentComponentCommand(
            repository=SpecificationRepository(root=ctx.root),
        ),
        ctx.args,
    )


def make_system_design_add_component_command(
    ctx: Context,
) -> tuple[SystemDesignAddComponentCommand, dict]:
    return (
        SystemDesignAddComponentCommand(
            repository=SpecificationRepository(root=ctx.root),
        ),
        ctx.args,
    )


def make_system_design_delete_component_command(
    ctx: Context,
) -> tuple[SystemDesignDeleteComponentCommand, dict]:
    return (
        SystemDesignDeleteComponentCommand(
            repository=SpecificationRepository(root=ctx.root),
        ),
        ctx.args,
    )


def make_system_design_update_component_command(
    ctx: Context,
) -> tuple[SystemDesignUpdateComponentCommand, dict]:
    return (
        SystemDesignUpdateComponentCommand(
            repository=SpecificationRepository(root=ctx.root),
        ),
        ctx.args,
    )


def make_system_design_approve_component_command(
    ctx: Context,
) -> tuple[SystemDesignApproveComponentCommand, dict]:
    return (
        SystemDesignApproveComponentCommand(
            repository=SpecificationRepository(root=ctx.root),
        ),
        ctx.args,
    )


def make_system_design_send_message_command(
    ctx: Context,
) -> tuple[SystemDesignSendMessageCommand, dict]:
    config = yaml.safe_load(
        (ctx.root / "AGENT.yaml").read_text(encoding="utf-8"),
    )
    agent_config = config["agents"]["system_designer"]
    provider = agent_config["provider"]

    skill_repository = SkillRepository(root=ctx.root)

    tool_factories = {
        Tools.READ: lambda: ReadTool(root=ctx.root),
        Tools.APPEND: lambda: AppendTool(root=ctx.root),
        Tools.PATCH: lambda: PatchTool(root=ctx.root),
        Tools.BASH: lambda: BashTool(root=ctx.root),
        Tools.LOAD_SKILL: lambda: LoadSkillTool(
            repository=skill_repository,
        ),
    }

    guardrail_factories = {
        Tools.READ: lambda: WorkspaceGuardrail(root=ctx.root),
        Tools.APPEND: lambda: WorkspaceGuardrail(root=ctx.root),
        Tools.PATCH: lambda: WorkspaceGuardrail(root=ctx.root),
        Tools.BASH: lambda: BashGuardrail(),
    }

    selected_tools = [Tools(name) for name in agent_config["tools"]]

    agent = Agent(
        llm_client=LLMClient(
            client=AsyncOpenAI(
                base_url=provider["base_url"],
                api_key=provider["api_key"],
            ).chat.completions,
            model=provider["model"],
            opts={key: value for key, value in provider.items() if key not in {"base_url", "api_key", "model"}},
        ),
        queue=ctx.queue,
        prompt_provider=PromptProvider(
            system=SPECIFICATOR_SYSTEM,
            user_template=SPECIFICATOR_USER_TEMPLATE,
            final=SPECIFICATOR_FINAL,
        ),
        skill_repository=skill_repository,
        tools=[tool_factories[tool]() for tool in selected_tools],
        guardrails=[guardrail_factories[tool]() for tool in selected_tools if tool in guardrail_factories],
        response_parsers=[
            OpenAIResponseParser(),
            QwenResponseParser(),
        ],
        num_iterations=agent_config["max_iterations"],
    )

    return (
        SystemDesignSendMessageCommand(
            repository=SpecificationRepository(root=ctx.root),
            agent=agent,
        ),
        ctx.args,
    )


def make_system_design_preview_command(
    ctx: Context,
) -> tuple[SystemDesignPreviewCommand, dict]:
    return (
        SystemDesignPreviewCommand(
            repository=SpecificationRepository(root=ctx.root),
            composer=Composer(),
        ),
        ctx.args,
    )


def make_system_design_save_command(
    ctx: Context,
) -> tuple[SystemDesignSaveCommand, dict]:
    return (
        SystemDesignSaveCommand(
            repository=SpecificationRepository(root=ctx.root),
        ),
        ctx.args,
    )
