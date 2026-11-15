from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Protocol

import yaml
from openai import AsyncOpenAI

from internal.agent import Agent
from internal.commands import WorkflowRunCommand
from internal.guardrails import BashGuardrail, WorkspaceGuardrail
from internal.llm import LLMClient
from internal.models import Tools
from internal.parsers.graph import GraphParser
from internal.parsers.task import TaskParser
from internal.promptprovider import PromptProvider
from internal.repositories import (
    ConstitutionRepository,
    SkillRepository,
    TaskRepository,
    WorkflowRepository,
)
from internal.responseparsers import OpenAIResponseParser
from internal.templates import (
    FIXER_FINAL,
    FIXER_SYSTEM,
    FIXER_USER_TEMPLATE,
    IMPLEMENTER_FINAL,
    IMPLEMENTER_SYSTEM,
    IMPLEMENTER_USER_TEMPLATE,
    RESEARCHER_FINAL,
    RESEARCHER_SYSTEM,
    RESEARCHER_USER_TEMPLATE,
    TESTER_FINAL,
    TESTER_SYSTEM,
    TESTER_USER_TEMPLATE,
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


class WorkflowRunFactory:
    def create(
        self,
        ctx: Context,
    ) -> tuple[WorkflowRunCommand, dict]:
        root = ctx.root
        args = ctx.args

        config = yaml.safe_load(
            (root / "AGENT.yaml").read_text(encoding="utf-8"),
        )

        agent_configs = config["agents"]
        skill_repository = SkillRepository(root=root)

        researcher_config = agent_configs["researcher"]
        researcher_provider = researcher_config["provider"]
        researcher_client = AsyncOpenAI(
            base_url=researcher_provider["base_url"],
            api_key=researcher_provider["api_key"],
        )

        researcher_agent = Agent(
            llm_client=LLMClient(
                client=researcher_client.chat.completions,
                model=researcher_provider["model"],
                opts={
                    key: value
                    for key, value in researcher_provider.items()
                    if key not in {"base_url", "api_key", "model"}
                },
            ),
            queue=ctx.queue,
            prompt_provider=PromptProvider(
                system=RESEARCHER_SYSTEM,
                user_template=RESEARCHER_USER_TEMPLATE,
                final=RESEARCHER_FINAL,
            ),
            skill_repository=skill_repository,
            tools=[
                {
                    Tools.READ: ReadTool(root=root),
                    Tools.BASH: BashTool(root=root),
                }[name]
                for name in researcher_config["tools"]
            ],
            guardrails=[WorkspaceGuardrail(root=root) for name in researcher_config["tools"] if name == Tools.READ]
            + [BashGuardrail() for name in researcher_config["tools"] if name == Tools.BASH],
            response_parsers=[OpenAIResponseParser()],
            num_iterations=researcher_config["max_iterations"],
        )

        implementer_config = agent_configs["implementer"]
        implementer_provider = implementer_config["provider"]
        implementer_client = AsyncOpenAI(
            base_url=implementer_provider["base_url"],
            api_key=implementer_provider["api_key"],
        )

        implementer_agent = Agent(
            llm_client=LLMClient(
                client=implementer_client.chat.completions,
                model=implementer_provider["model"],
                opts={
                    key: value
                    for key, value in implementer_provider.items()
                    if key not in {"base_url", "api_key", "model"}
                },
            ),
            queue=ctx.queue,
            prompt_provider=PromptProvider(
                system=IMPLEMENTER_SYSTEM,
                user_template=IMPLEMENTER_USER_TEMPLATE,
                final=IMPLEMENTER_FINAL,
            ),
            skill_repository=skill_repository,
            tools=[
                {
                    Tools.READ: ReadTool(root=root),
                    Tools.APPEND: AppendTool(root=root),
                    Tools.PATCH: PatchTool(root=root),
                    Tools.LOAD_SKILL: LoadSkillTool(
                        repository=skill_repository,
                    ),
                }[name]
                for name in implementer_config["tools"]
            ],
            guardrails=[
                WorkspaceGuardrail(root=root)
                for name in implementer_config["tools"]
                if name in {Tools.READ, Tools.APPEND, Tools.PATCH}
            ],
            response_parsers=[OpenAIResponseParser()],
            num_iterations=implementer_config["max_iterations"],
        )

        tester_config = agent_configs["tester"]
        tester_provider = tester_config["provider"]
        tester_client = AsyncOpenAI(
            base_url=tester_provider["base_url"],
            api_key=tester_provider["api_key"],
        )

        tester_agent = Agent(
            llm_client=LLMClient(
                client=tester_client.chat.completions,
                model=tester_provider["model"],
                opts={
                    key: value for key, value in tester_provider.items() if key not in {"base_url", "api_key", "model"}
                },
            ),
            queue=ctx.queue,
            prompt_provider=PromptProvider(
                system=TESTER_SYSTEM,
                user_template=TESTER_USER_TEMPLATE,
                final=TESTER_FINAL,
            ),
            skill_repository=skill_repository,
            tools=[
                {
                    Tools.APPEND: AppendTool(root=root),
                    Tools.LOAD_SKILL: LoadSkillTool(
                        repository=skill_repository,
                    ),
                    Tools.BASH: BashTool(root=root),
                    Tools.READ: ReadTool(root=root),
                }[name]
                for name in tester_config["tools"]
            ],
            guardrails=[
                WorkspaceGuardrail(root=root) for name in tester_config["tools"] if name in {Tools.READ, Tools.APPEND}
            ]
            + [BashGuardrail() for name in tester_config["tools"] if name == Tools.BASH],
            response_parsers=[OpenAIResponseParser()],
            num_iterations=tester_config["max_iterations"],
        )

        fixer_config = agent_configs["fixer"]
        fixer_provider = fixer_config["provider"]
        fixer_client = AsyncOpenAI(
            base_url=fixer_provider["base_url"],
            api_key=fixer_provider["api_key"],
        )

        fixer_agent = Agent(
            llm_client=LLMClient(
                client=fixer_client.chat.completions,
                model=fixer_provider["model"],
                opts={
                    key: value for key, value in fixer_provider.items() if key not in {"base_url", "api_key", "model"}
                },
            ),
            queue=ctx.queue,
            prompt_provider=PromptProvider(
                system=FIXER_SYSTEM,
                user_template=FIXER_USER_TEMPLATE,
                final=FIXER_FINAL,
            ),
            skill_repository=skill_repository,
            tools=[
                {
                    Tools.BASH: BashTool(root=root),
                    Tools.READ: ReadTool(root=root),
                    Tools.PATCH: PatchTool(root=root),
                    Tools.LOAD_SKILL: LoadSkillTool(
                        repository=skill_repository,
                    ),
                }[name]
                for name in fixer_config["tools"]
            ],
            guardrails=[
                WorkspaceGuardrail(root=root) for name in fixer_config["tools"] if name in {Tools.READ, Tools.PATCH}
            ]
            + [BashGuardrail() for name in fixer_config["tools"] if name == Tools.BASH],
            response_parsers=[OpenAIResponseParser()],
            num_iterations=fixer_config["max_iterations"],
        )

        command = WorkflowRunCommand(
            task_repository=TaskRepository(root=root),
            workflow_repository=WorkflowRepository(root=root),
            constitution_repository=ConstitutionRepository(root=root),
            task_parser=TaskParser(),
            graph_parser=GraphParser(),
            researcher_agent=researcher_agent,
            implementer_agent=implementer_agent,
            tester_agent=tester_agent,
            fixer_agent=fixer_agent,
        )

        data = {
            "workflow_id": args["workflow_id"],
        }

        return command, data
