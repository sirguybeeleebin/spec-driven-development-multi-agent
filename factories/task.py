from __future__ import annotations

import yaml
from openai import AsyncOpenAI

from agent import Agent
from commands import TaskAddCommand, TaskRunCommand
from composer import Composer
from context import Context
from guardrails import BashGuardrail, WorkspaceGuardrail
from llm import LLMClient
from models import Tools
from parsers import TaskParser
from promptprovider import PromptProvider
from repositories import (
    ConstitutionRepository,
    SkillRepository,
    SpecificationRepository,
    TaskRepository,
)
from responseparsers import OpenAIResponseParser, QwenResponseParser
from templates import (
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
from tools import AppendTool, BashTool, LoadSkillTool, PatchTool, ReadTool


def make_task_add_command(
    ctx: Context,
) -> tuple[TaskAddCommand, dict]:
    return (
        TaskAddCommand(
            specification_repository=SpecificationRepository(root=ctx.root),
            task_repository=TaskRepository(root=ctx.root),
            specification_composer=Composer(),
        ),
        ctx.args,
    )


def make_task_run_command(
    ctx: Context,
) -> tuple[TaskRunCommand, dict]:
    config = yaml.safe_load(
        (ctx.root / "AGENT.yaml").read_text(encoding="utf-8"),
    )

    tool_factories = {
        Tools.READ: lambda: ReadTool(root=ctx.root),
        Tools.APPEND: lambda: AppendTool(root=ctx.root),
        Tools.PATCH: lambda: PatchTool(root=ctx.root),
        Tools.BASH: lambda: BashTool(root=ctx.root),
        Tools.LOAD_SKILL: lambda: LoadSkillTool(
            repository=SkillRepository(root=ctx.root),
        ),
    }

    guardrail_factories = {
        Tools.READ: lambda: WorkspaceGuardrail(root=ctx.root),
        Tools.APPEND: lambda: WorkspaceGuardrail(root=ctx.root),
        Tools.PATCH: lambda: WorkspaceGuardrail(root=ctx.root),
        Tools.BASH: lambda: BashGuardrail(),
    }

    researcher_config = config["agents"]["researcher"]
    researcher_provider = researcher_config["provider"]
    researcher_tools = [Tools(name) for name in researcher_config["tools"]]

    researcher_agent = Agent(
        llm_client=LLMClient(
            client=AsyncOpenAI(
                base_url=researcher_provider["base_url"],
                api_key=researcher_provider["api_key"],
            ).chat.completions,
            model=researcher_provider["model"],
            opts={
                key: value for key, value in researcher_provider.items() if key not in {"base_url", "api_key", "model"}
            },
        ),
        queue=ctx.queue,
        prompt_provider=PromptProvider(
            system=RESEARCHER_SYSTEM,
            user_template=RESEARCHER_USER_TEMPLATE,
            final=RESEARCHER_FINAL,
        ),
        skill_repository=SkillRepository(root=ctx.root),
        tools=[tool_factories[tool]() for tool in researcher_tools],
        guardrails=[guardrail_factories[tool]() for tool in researcher_tools if tool in guardrail_factories],
        response_parsers=[
            OpenAIResponseParser(),
            QwenResponseParser(),
        ],
        num_iterations=researcher_config["max_iterations"],
    )

    implementer_config = config["agents"]["implementer"]
    implementer_provider = implementer_config["provider"]
    implementer_tools = [Tools(name) for name in implementer_config["tools"]]

    implementer_agent = Agent(
        llm_client=LLMClient(
            client=AsyncOpenAI(
                base_url=implementer_provider["base_url"],
                api_key=implementer_provider["api_key"],
            ).chat.completions,
            model=implementer_provider["model"],
            opts={
                key: value for key, value in implementer_provider.items() if key not in {"base_url", "api_key", "model"}
            },
        ),
        queue=ctx.queue,
        prompt_provider=PromptProvider(
            system=IMPLEMENTER_SYSTEM,
            user_template=IMPLEMENTER_USER_TEMPLATE,
            final=IMPLEMENTER_FINAL,
        ),
        skill_repository=SkillRepository(root=ctx.root),
        tools=[tool_factories[tool]() for tool in implementer_tools],
        guardrails=[guardrail_factories[tool]() for tool in implementer_tools if tool in guardrail_factories],
        response_parsers=[
            OpenAIResponseParser(),
            QwenResponseParser(),
        ],
        num_iterations=implementer_config["max_iterations"],
    )

    tester_config = config["agents"]["tester"]
    tester_provider = tester_config["provider"]
    tester_tools = [Tools(name) for name in tester_config["tools"]]

    tester_agent = Agent(
        llm_client=LLMClient(
            client=AsyncOpenAI(
                base_url=tester_provider["base_url"],
                api_key=tester_provider["api_key"],
            ).chat.completions,
            model=tester_provider["model"],
            opts={key: value for key, value in tester_provider.items() if key not in {"base_url", "api_key", "model"}},
        ),
        queue=ctx.queue,
        prompt_provider=PromptProvider(
            system=TESTER_SYSTEM,
            user_template=TESTER_USER_TEMPLATE,
            final=TESTER_FINAL,
        ),
        skill_repository=SkillRepository(root=ctx.root),
        tools=[tool_factories[tool]() for tool in tester_tools],
        guardrails=[guardrail_factories[tool]() for tool in tester_tools if tool in guardrail_factories],
        response_parsers=[
            OpenAIResponseParser(),
            QwenResponseParser(),
        ],
        num_iterations=tester_config["max_iterations"],
    )

    fixer_config = config["agents"]["fixer"]
    fixer_provider = fixer_config["provider"]
    fixer_tools = [Tools(name) for name in fixer_config["tools"]]

    fixer_agent = Agent(
        llm_client=LLMClient(
            client=AsyncOpenAI(
                base_url=fixer_provider["base_url"],
                api_key=fixer_provider["api_key"],
            ).chat.completions,
            model=fixer_provider["model"],
            opts={key: value for key, value in fixer_provider.items() if key not in {"base_url", "api_key", "model"}},
        ),
        queue=ctx.queue,
        prompt_provider=PromptProvider(
            system=FIXER_SYSTEM,
            user_template=FIXER_USER_TEMPLATE,
            final=FIXER_FINAL,
        ),
        skill_repository=SkillRepository(root=ctx.root),
        tools=[tool_factories[tool]() for tool in fixer_tools],
        guardrails=[guardrail_factories[tool]() for tool in fixer_tools if tool in guardrail_factories],
        response_parsers=[
            OpenAIResponseParser(),
            QwenResponseParser(),
        ],
        num_iterations=fixer_config["max_iterations"],
    )

    return (
        TaskRunCommand(
            task_repository=TaskRepository(root=ctx.root),
            constitution_repository=ConstitutionRepository(root=ctx.root),
            task_parser=TaskParser(),
            researcher_agent=researcher_agent,
            implementer_agent=implementer_agent,
            tester_agent=tester_agent,
            fixer_agent=fixer_agent,
        ),
        ctx.args,
    )
