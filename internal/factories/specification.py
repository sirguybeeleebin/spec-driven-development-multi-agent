from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Protocol

import yaml
from openai import AsyncOpenAI

from internal.agent import Agent
from internal.commands import (
    SpecificationAddNodeCommand,
    SpecificationApproveLeafCommand,
    SpecificationDeleteNodeCommand,
    SpecificationGetNodeCommand,
    SpecificationGetStateCommand,
    SpecificationPreviewCommand,
    SpecificationSaveCommand,
    SpecificationSelectNodeCommand,
    SpecificationSendMessageCommand,
    SpecificationUpdateLeafCommand,
)
from internal.composers import SpecificationComposer
from internal.guardrails import BashGuardrail, WorkspaceGuardrail
from internal.llm import LLMClient
from internal.models import Tools
from internal.promptprovider import PromptProvider
from internal.repositories import SkillRepository, SpecificationRepository
from internal.responseparsers import OpenAIResponseParser, QwenResponseParser
from internal.templates import (
    BUILDER_FINAL,
    BUILDER_SYSTEM,
    BUILDER_USER_TEMPLATE,
)
from internal.tools import (
    AppendTool,
    BashTool,
    LoadSkillTool,
    PatchTool,
    ReadTool,
)


class Context(Protocol):
    @property
    def root(self) -> Path: ...

    @property
    def args(self) -> dict: ...

    @property
    def queue(self) -> asyncio.Queue: ...


class SpecificationGetStateFactory:
    def create(
        self,
        ctx: Context,
    ) -> tuple[SpecificationGetStateCommand, dict]:
        command = SpecificationGetStateCommand(
            repository=SpecificationRepository(root=ctx.root),
        )

        data = {
            "specification_id": ctx.args["specification_id"],
        }

        return command, data


class SpecificationSelectNodeFactory:
    def create(
        self,
        ctx: Context,
    ) -> tuple[SpecificationSelectNodeCommand, dict]:
        command = SpecificationSelectNodeCommand(
            repository=SpecificationRepository(root=ctx.root),
        )

        data = {
            "specification_id": ctx.args["specification_id"],
            "node_id": ctx.args["node_id"],
        }

        return command, data


class SpecificationGetNodeFactory:
    def create(
        self,
        ctx: Context,
    ) -> tuple[SpecificationGetNodeCommand, dict]:
        command = SpecificationGetNodeCommand(
            repository=SpecificationRepository(root=ctx.root),
        )

        data = {
            "specification_id": ctx.args["specification_id"],
            "node_id": ctx.args["node_id"],
        }

        return command, data


class SpecificationAddNodeFactory:
    def create(
        self,
        ctx: Context,
    ) -> tuple[SpecificationAddNodeCommand, dict]:
        command = SpecificationAddNodeCommand(
            repository=SpecificationRepository(root=ctx.root),
        )

        data = {
            "specification_id": ctx.args["specification_id"],
            "parent_id": ctx.args["parent_id"],
            "component_type": ctx.args["component_type"],
            "name": ctx.args["name"],
        }

        return command, data


class SpecificationDeleteNodeFactory:
    def create(
        self,
        ctx: Context,
    ) -> tuple[SpecificationDeleteNodeCommand, dict]:
        command = SpecificationDeleteNodeCommand(
            repository=SpecificationRepository(root=ctx.root),
        )

        data = {
            "specification_id": ctx.args["specification_id"],
            "node_id": ctx.args["node_id"],
        }

        return command, data


class SpecificationUpdateLeafFactory:
    def create(
        self,
        ctx: Context,
    ) -> tuple[SpecificationUpdateLeafCommand, dict]:
        command = SpecificationUpdateLeafCommand(
            repository=SpecificationRepository(root=ctx.root),
        )

        data = {
            "specification_id": ctx.args["specification_id"],
            "node_id": ctx.args["node_id"],
            "value": ctx.args["value"],
        }

        return command, data


class SpecificationApproveLeafFactory:
    def create(
        self,
        ctx: Context,
    ) -> tuple[SpecificationApproveLeafCommand, dict]:
        command = SpecificationApproveLeafCommand(
            repository=SpecificationRepository(root=ctx.root),
        )

        data = {
            "specification_id": ctx.args["specification_id"],
            "node_id": ctx.args["node_id"],
        }

        return command, data


class SpecificationSendMessageFactory:
    def create(
        self,
        ctx: Context,
    ) -> tuple[SpecificationSendMessageCommand, dict]:
        root = ctx.root
        args = ctx.args

        config = yaml.safe_load(
            (root / "AGENT.yaml").read_text(encoding="utf-8"),
        )

        agent_config = config["agents"]["builder"]
        provider = agent_config["provider"]

        client = AsyncOpenAI(
            base_url=provider["base_url"],
            api_key=provider["api_key"],
        )

        llm_client = LLMClient(
            client=client.chat.completions,
            model=provider["model"],
            opts={key: value for key, value in provider.items() if key not in {"base_url", "api_key", "model"}},
        )

        skill_repository = SkillRepository(root=root)

        tools = []
        guardrails = []

        for tool in agent_config["tools"]:
            if tool == Tools.READ:
                tools.append(ReadTool(root=root))
                guardrails.append(WorkspaceGuardrail(root=root))

            elif tool == Tools.APPEND:
                tools.append(AppendTool(root=root))
                guardrails.append(WorkspaceGuardrail(root=root))

            elif tool == Tools.PATCH:
                tools.append(PatchTool(root=root))
                guardrails.append(WorkspaceGuardrail(root=root))

            elif tool == Tools.BASH:
                tools.append(BashTool(root=root))
                guardrails.append(BashGuardrail())

            elif tool == Tools.LOAD_SKILL:
                tools.append(
                    LoadSkillTool(repository=skill_repository),
                )

        agent = Agent(
            llm_client=llm_client,
            queue=ctx.queue,
            prompt_provider=PromptProvider(
                system=BUILDER_SYSTEM,
                user_template=BUILDER_USER_TEMPLATE,
                final=BUILDER_FINAL,
            ),
            skill_repository=skill_repository,
            tools=tools,
            guardrails=guardrails,
            response_parsers=[
                OpenAIResponseParser(),
                QwenResponseParser(),
            ],
            num_iterations=agent_config["max_iterations"],
        )

        command = SpecificationSendMessageCommand(
            repository=SpecificationRepository(root=root),
            agent=agent,
        )

        data = {
            "specification_id": args["specification_id"],
            "node_id": args["node_id"],
            "message": args["message"],
        }

        return command, data


class SpecificationPreviewFactory:
    def create(
        self,
        ctx: Context,
    ) -> tuple[SpecificationPreviewCommand, dict]:
        command = SpecificationPreviewCommand(
            repository=SpecificationRepository(root=ctx.root),
            composer=SpecificationComposer(),
        )

        data = {
            "specification_id": ctx.args["specification_id"],
        }

        return command, data


class SpecificationSaveFactory:
    def create(
        self,
        ctx: Context,
    ) -> tuple[SpecificationSaveCommand, dict]:
        command = SpecificationSaveCommand(
            repository=SpecificationRepository(root=ctx.root),
        )

        data = {
            "specification_id": ctx.args["specification_id"],
        }

        return command, data
