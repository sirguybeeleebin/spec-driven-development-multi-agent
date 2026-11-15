from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

import yaml
from openai import AsyncOpenAI

from internal.agent import Agent
from internal.commands import (
    AddItemCommand,
    ApproveItemCommand,
    ApproveSectionCommand,
    BuildCommand,
    GetStateCommand,
    MessageCommand,
    PreviewCommand,
    SaveCommand,
    SelectItemCommand,
)
from internal.guardrails import BashGuardrail, WorkspaceGuardrail
from internal.models import Agents, Tools
from internal.promptproviders import TaskSectionPromptProvider
from internal.prompts import (
    TASK_SECTION_FINAL,
    TASK_SECTION_SYSTEM,
    TASK_SECTION_USER_TEMPLATE,
)
from internal.repositories import (
    SkillRepository,
    TaskRepository,
    TaskSectionRepository,
)
from internal.responseparsers import OpenAIResponseParser, QwenResponseParser
from internal.tools import (
    AppendTool,
    BashTool,
    LoadSkillTool,
    PatchTool,
    ReadTool,
)


class AddItemFactory:
    def create_components(
        self,
        args: dict[str, Any],
        writer: asyncio.StreamWriter,
    ) -> AddItemCommand:
        root = Path(args["root"])

        return AddItemCommand(
            repository=TaskSectionRepository(root=root),
            writer=writer,
        )

    def create_inputs(self, args: dict[str, Any]) -> dict:
        return {
            "task_id": args["task_id"],
            "section": args["section"],
        }


class ApproveItemFactory:
    def create_components(
        self,
        args: dict[str, Any],
        writer: asyncio.StreamWriter,
    ) -> ApproveItemCommand:
        root = Path(args["root"])

        return ApproveItemCommand(
            repository=TaskSectionRepository(root=root),
            writer=writer,
        )

    def create_inputs(self, args: dict[str, Any]) -> dict:
        return {
            "task_id": args["task_id"],
            "item_id": args["item_id"],
        }


class ApproveSectionFactory:
    def create_components(
        self,
        args: dict[str, Any],
        writer: asyncio.StreamWriter,
    ) -> ApproveSectionCommand:
        root = Path(args["root"])

        return ApproveSectionCommand(
            repository=TaskSectionRepository(root=root),
            writer=writer,
        )

    def create_inputs(self, args: dict[str, Any]) -> dict:
        return {
            "task_id": args["task_id"],
            "section": args["section"],
        }


class BuildFactory:
    def create_components(
        self,
        args: dict[str, Any],
        writer: asyncio.StreamWriter,
    ) -> BuildCommand:
        root = Path(args["root"])

        return BuildCommand(
            repository=TaskSectionRepository(root=root),
            writer=writer,
        )

    def create_inputs(self, args: dict[str, Any]) -> dict:
        return {
            "task_id": args["task_id"],
        }


class GetStateFactory:
    def create_components(
        self,
        args: dict[str, Any],
        writer: asyncio.StreamWriter,
    ) -> GetStateCommand:
        root = Path(args["root"])

        return GetStateCommand(
            repository=TaskSectionRepository(root=root),
            writer=writer,
        )

    def create_inputs(self, args: dict[str, Any]) -> dict:
        return {
            "task_id": args["task_id"],
        }


class MessageFactory:
    def create_components(
        self,
        args: dict[str, Any],
        writer: asyncio.StreamWriter,
    ) -> MessageCommand:
        root = Path(args["root"])

        config_path = root / "AGENT.yaml"
        config = yaml.safe_load(config_path.read_text(encoding="utf-8"))

        agent_config = config["agents"][Agents.TASK_BUILDER]
        provider = agent_config["provider"]

        client = AsyncOpenAI(
            base_url=provider["base_url"],
            api_key=provider["api_key"],
        )

        opts = {key: value for key, value in provider.items() if key not in {"base_url", "api_key", "model"}}

        skill_loader = SkillRepository(root=root)

        tools = []
        guardrails = []

        for tool_name in agent_config.get("tools", []):
            match tool_name:
                case Tools.BASH:
                    tools.append(BashTool(root=root))
                    guardrails.append(BashGuardrail())

                case Tools.READ:
                    tools.append(ReadTool(root=root))
                    guardrails.append(WorkspaceGuardrail(root=root))

                case Tools.PATCH:
                    tools.append(PatchTool(root=root))
                    guardrails.append(WorkspaceGuardrail(root=root))

                case Tools.APPEND:
                    tools.append(AppendTool(root=root))
                    guardrails.append(WorkspaceGuardrail(root=root))

                case Tools.LOAD_SKILL:
                    tools.append(LoadSkillTool(loader=skill_loader))

        agent = Agent(
            client=client.chat.completions,
            model=provider["model"],
            opts=opts,
            tools=tools,
            guardrails=guardrails,
            prompt_provider=TaskSectionPromptProvider(
                system_template=TASK_SECTION_SYSTEM,
                user_template=TASK_SECTION_USER_TEMPLATE,
                final_prompt=TASK_SECTION_FINAL,
            ),
            skill_loader=skill_loader,
            response_parsers=[
                OpenAIResponseParser(),
                QwenResponseParser(),
            ],
            writer=writer,
            num_iterations=agent_config["max_iterations"],
        )

        return MessageCommand(
            repository=TaskSectionRepository(root=root),
            agent=agent,
            writer=writer,
        )

    def create_inputs(self, args: dict[str, Any]) -> dict:
        return {
            "task_id": args["task_id"],
            "section": args["section"],
            "message": args["message"],
        }


class SelectItemFactory:
    def create_components(
        self,
        args: dict[str, Any],
        writer: asyncio.StreamWriter,
    ) -> SelectItemCommand:
        root = Path(args["root"])

        return SelectItemCommand(
            repository=TaskSectionRepository(root=root),
            writer=writer,
        )

    def create_inputs(self, args: dict[str, Any]) -> dict:
        return {
            "task_id": args["task_id"],
            "item_id": args["item_id"],
        }


class PreviewFactory:
    def create_components(
        self,
        args: dict[str, Any],
        writer: asyncio.StreamWriter,
    ) -> PreviewCommand:
        root = Path(args["root"])

        return PreviewCommand(
            repository=TaskSectionRepository(root=root),
            writer=writer,
        )

    def create_inputs(self, args: dict[str, Any]) -> dict:
        return {
            "task_id": args["task_id"],
        }


class SaveFactory:
    def create_components(
        self,
        args: dict[str, Any],
        writer: asyncio.StreamWriter,
    ) -> SaveCommand:
        root = Path(args["root"])

        return SaveCommand(
            repository=TaskSectionRepository(root=root),
            task_repository=TaskRepository(root=root),
            writer=writer,
        )

    def create_inputs(self, args: dict[str, Any]) -> dict:
        return {
            "task_id": args["task_id"],
        }
