from __future__ import annotations

import asyncio
from pathlib import Path

import yaml
from openai import AsyncOpenAI

from internal.agent import Agent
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
from internal.guardrails import BashGuardrail, WorkspaceGuardrail
from internal.models import Tools
from internal.promptprovider import PromptProvider
from internal.repositories import SkillRepository, TaskRepository
from internal.responseparsers import OpenAIResponseParser, QwenResponseParser
from internal.templates.builder import (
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


class BuilderAddItemFactory:
    def create(
        self,
        request: dict,
        queue: asyncio.Queue,
    ) -> tuple[BuilderAddItemCommand, dict]:
        command = BuilderAddItemCommand(
            repository=TaskRepository(root=Path(request["root"])),
        )
        return command, request["args"]


class BuilderApproveItemFactory:
    def create(
        self,
        request: dict,
        queue: asyncio.Queue,
    ) -> tuple[BuilderApproveItemCommand, dict]:
        command = BuilderApproveItemCommand(
            repository=TaskRepository(root=Path(request["root"])),
        )
        return command, request["args"]


class BuilderApproveSectionFactory:
    def create(
        self,
        request: dict,
        queue: asyncio.Queue,
    ) -> tuple[BuilderApproveSectionCommand, dict]:
        command = BuilderApproveSectionCommand(
            repository=TaskRepository(root=Path(request["root"])),
        )
        return command, request["args"]


class BuilderDeleteItemFactory:
    def create(
        self,
        request: dict,
        queue: asyncio.Queue,
    ) -> tuple[BuilderDeleteItemCommand, dict]:
        command = BuilderDeleteItemCommand(
            repository=TaskRepository(root=Path(request["root"])),
        )
        return command, request["args"]


class BuilderGetStateFactory:
    def create(
        self,
        request: dict,
        queue: asyncio.Queue,
    ) -> tuple[BuilderGetStateCommand, dict]:
        command = BuilderGetStateCommand(
            repository=TaskRepository(root=Path(request["root"])),
        )
        return command, request["args"]


class BuilderSaveFactory:
    def create(
        self,
        request: dict,
        queue: asyncio.Queue,
    ) -> tuple[BuilderSaveCommand, dict]:
        command = BuilderSaveCommand(
            repository=TaskRepository(root=Path(request["root"])),
        )
        return command, request["args"]


class BuilderSelectItemFactory:
    def create(
        self,
        request: dict,
        queue: asyncio.Queue,
    ) -> tuple[BuilderSelectItemCommand, dict]:
        command = BuilderSelectItemCommand(
            repository=TaskRepository(root=Path(request["root"])),
        )
        return command, request["args"]


class BuilderMessageFactory:
    def create(
        self,
        request: dict,
        queue: asyncio.Queue,
    ) -> tuple[BuilderMessageCommand, dict]:
        root = Path(request["root"])

        with (root / "AGENT.yaml").open(encoding="utf-8") as file:
            config = yaml.safe_load(file)

        agent_config = config["agents"]["BUILDER"]
        provider = agent_config["provider"]

        client = AsyncOpenAI(
            base_url=provider["base_url"],
            api_key=provider["api_key"],
        )

        opts = {key: value for key, value in provider.items() if key not in {"base_url", "api_key", "model"}}

        skill_repository = SkillRepository(root=root)
        tools = []
        guardrails = []

        for tool_name in agent_config["tools"]:
            match tool_name:
                case Tools.READ:
                    tools.append(ReadTool(root=root))
                    guardrails.append(WorkspaceGuardrail(root=root))

                case Tools.APPEND:
                    tools.append(AppendTool(root=root))
                    guardrails.append(WorkspaceGuardrail(root=root))

                case Tools.PATCH:
                    tools.append(PatchTool(root=root))
                    guardrails.append(WorkspaceGuardrail(root=root))

                case Tools.BASH:
                    tools.append(BashTool(root=root))
                    guardrails.append(BashGuardrail())

                case Tools.LOAD_SKILL:
                    tools.append(
                        LoadSkillTool(repository=skill_repository),
                    )

        prompt_provider = PromptProvider(
            system=BUILDER_SYSTEM,
            user_template=BUILDER_USER_TEMPLATE,
            final=BUILDER_FINAL,
        )

        agent = Agent(
            client=client.chat.completions,
            queue=queue,
            model=provider["model"],
            prompt_provider=prompt_provider,
            skill_repository=skill_repository,
            tools=tools,
            guardrails=guardrails,
            response_parsers=[
                OpenAIResponseParser(),
                QwenResponseParser(),
            ],
            num_iterations=agent_config["max_iterations"],
            opts=opts,
        )

        command = BuilderMessageCommand(
            repository=TaskRepository(root=root),
            agent=agent,
        )

        return command, request["args"]
