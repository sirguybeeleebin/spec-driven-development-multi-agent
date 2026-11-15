from __future__ import annotations

import asyncio
from pathlib import Path

import yaml
from openai import AsyncOpenAI

from internal.agent import Agent
from internal.commands import (
    TaskCancelCommand,
    TaskListCommand,
    TaskRunCommand,
)
from internal.guardrails import BashGuardrail, WorkspaceGuardrail
from internal.models import Tools
from internal.parsers import (
    parse_gherkin_fqns,
    parse_gherkin_given,
    parse_gherkin_scenario,
    parse_gherkin_scenarios,
    parse_gherkin_then,
    parse_gherkin_when,
    parse_goal,
    parse_participant_description,
    parse_participant_fqn,
    parse_participant_interface_code,
    parse_participant_interface_language,
    parse_participant_returns,
    parse_participant_steps,
    parse_participant_type,
    parse_participants,
    parse_sequence_code,
    parse_sequence_language,
)
from internal.promptprovider import PromptProvider
from internal.repositories import SkillRepository, TaskRepository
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


class TaskCancelFactory:
    def create(
        self,
        request: dict,
        queue: asyncio.Queue,
    ) -> tuple[TaskCancelCommand, dict]:
        command = TaskCancelCommand(
            repository=TaskRepository(root=Path(request["root"])),
        )
        return command, request["args"]


class TaskListFactory:
    def create(
        self,
        request: dict,
        queue: asyncio.Queue,
    ) -> tuple[TaskListCommand, dict]:
        command = TaskListCommand(
            repository=TaskRepository(root=Path(request["root"])),
        )
        return command, request["args"]


class TaskRunFactory:
    def create(
        self,
        request: dict,
        queue: asyncio.Queue,
    ) -> tuple[TaskRunCommand, dict]:
        root = Path(request["root"])
        args = request["args"]

        config = yaml.safe_load(
            (root / "AGENT.yaml").read_text(encoding="utf-8"),
        )

        task_text = (root / "tasks" / f"{args['task_id']}.md").read_text(encoding="utf-8")

        participants = [
            {
                "fqn": parse_participant_fqn(participant),
                "type": parse_participant_type(participant),
                "description": parse_participant_description(participant),
                "steps": parse_participant_steps(participant),
                "returns": parse_participant_returns(participant),
                "interface_language": parse_participant_interface_language(
                    participant,
                ),
                "interface_code": parse_participant_interface_code(
                    participant,
                ),
            }
            for participant in parse_participants(task_text)
        ]

        sequence = {
            "language": parse_sequence_language(task_text),
            "code": parse_sequence_code(task_text),
        }

        gherkins = [
            {
                "scenario": parse_gherkin_scenario(scenario),
                "fqns": parse_gherkin_fqns(scenario),
                "given": parse_gherkin_given(scenario),
                "when": parse_gherkin_when(scenario),
                "then": parse_gherkin_then(scenario),
            }
            for scenario in parse_gherkin_scenarios(task_text)
        ]

        task = {
            "goal": parse_goal(task_text),
            "participants": participants,
            "sequence": sequence,
            "gherkins": gherkins,
        }

        constitution = (root / "AGENT.md").read_text(encoding="utf-8")

        skill_repository = SkillRepository(root=root / "skills")

        researcher_config = config["researcher"]
        researcher_provider = researcher_config["provider"]

        researcher_client = AsyncOpenAI(
            base_url=researcher_provider["base_url"],
            api_key=researcher_provider["api_key"],
        )

        researcher_tools = {
            Tools.READ: ReadTool(root=root),
            Tools.BASH: BashTool(root=root),
        }

        researcher_guardrails = []

        for tool_name in researcher_config["tools"]:
            match tool_name:
                case Tools.READ:
                    researcher_guardrails.append(
                        WorkspaceGuardrail(root=root),
                    )
                case Tools.BASH:
                    researcher_guardrails.append(BashGuardrail())

        researcher_agent = Agent(
            client=researcher_client.chat.completions,
            queue=queue,
            model=researcher_provider["model"],
            prompt_provider=PromptProvider(
                system=RESEARCHER_SYSTEM,
                user_template=RESEARCHER_USER_TEMPLATE,
                final=RESEARCHER_FINAL,
            ),
            skill_repository=skill_repository,
            tools=[researcher_tools[name] for name in researcher_config["tools"]],
            guardrails=researcher_guardrails,
            response_parsers=[OpenAIResponseParser()],
            num_iterations=researcher_config["max_iterations"],
            opts={
                key: value for key, value in researcher_provider.items() if key not in {"base_url", "api_key", "model"}
            },
        )

        implementer_config = config["implementer"]
        implementer_provider = implementer_config["provider"]

        implementer_client = AsyncOpenAI(
            base_url=implementer_provider["base_url"],
            api_key=implementer_provider["api_key"],
        )

        implementer_tools = {
            Tools.READ: ReadTool(root=root),
            Tools.APPEND: AppendTool(root=root),
            Tools.PATCH: PatchTool(root=root),
            Tools.LOAD_SKILL: LoadSkillTool(
                repository=skill_repository,
            ),
        }

        implementer_guardrails = []

        for tool_name in implementer_config["tools"]:
            match tool_name:
                case Tools.READ | Tools.APPEND | Tools.PATCH:
                    implementer_guardrails.append(
                        WorkspaceGuardrail(root=root),
                    )
                case Tools.BASH:
                    implementer_guardrails.append(BashGuardrail())

        implementer_agent = Agent(
            client=implementer_client.chat.completions,
            queue=queue,
            model=implementer_provider["model"],
            prompt_provider=PromptProvider(
                system=IMPLEMENTER_SYSTEM,
                user_template=IMPLEMENTER_USER_TEMPLATE,
                final=IMPLEMENTER_FINAL,
            ),
            skill_repository=skill_repository,
            tools=[implementer_tools[name] for name in implementer_config["tools"]],
            guardrails=implementer_guardrails,
            response_parsers=[OpenAIResponseParser()],
            num_iterations=implementer_config["max_iterations"],
            opts={
                key: value for key, value in implementer_provider.items() if key not in {"base_url", "api_key", "model"}
            },
        )

        tester_config = config["tester"]
        tester_provider = tester_config["provider"]

        tester_client = AsyncOpenAI(
            base_url=tester_provider["base_url"],
            api_key=tester_provider["api_key"],
        )

        tester_tools = {
            Tools.APPEND: AppendTool(root=root),
            Tools.LOAD_SKILL: LoadSkillTool(
                repository=skill_repository,
            ),
            Tools.BASH: BashTool(root=root),
            Tools.READ: ReadTool(root=root),
        }

        tester_guardrails = []

        for tool_name in tester_config["tools"]:
            match tool_name:
                case Tools.READ | Tools.APPEND:
                    tester_guardrails.append(
                        WorkspaceGuardrail(root=root),
                    )
                case Tools.BASH:
                    tester_guardrails.append(BashGuardrail())

        tester_agent = Agent(
            client=tester_client.chat.completions,
            queue=queue,
            model=tester_provider["model"],
            prompt_provider=PromptProvider(
                system=TESTER_SYSTEM,
                user_template=TESTER_USER_TEMPLATE,
                final=TESTER_FINAL,
            ),
            skill_repository=skill_repository,
            tools=[tester_tools[name] for name in tester_config["tools"]],
            guardrails=tester_guardrails,
            response_parsers=[OpenAIResponseParser()],
            num_iterations=tester_config["max_iterations"],
            opts={key: value for key, value in tester_provider.items() if key not in {"base_url", "api_key", "model"}},
        )

        fixer_config = config["fixer"]
        fixer_provider = fixer_config["provider"]

        fixer_client = AsyncOpenAI(
            base_url=fixer_provider["base_url"],
            api_key=fixer_provider["api_key"],
        )

        fixer_tools = {
            Tools.BASH: BashTool(root=root),
            Tools.READ: ReadTool(root=root),
            Tools.PATCH: PatchTool(root=root),
            Tools.LOAD_SKILL: LoadSkillTool(
                repository=skill_repository,
            ),
        }

        fixer_guardrails = []

        for tool_name in fixer_config["tools"]:
            match tool_name:
                case Tools.READ | Tools.PATCH:
                    fixer_guardrails.append(
                        WorkspaceGuardrail(root=root),
                    )
                case Tools.BASH:
                    fixer_guardrails.append(BashGuardrail())

        fixer_agent = Agent(
            client=fixer_client.chat.completions,
            queue=queue,
            model=fixer_provider["model"],
            prompt_provider=PromptProvider(
                system=FIXER_SYSTEM,
                user_template=FIXER_USER_TEMPLATE,
                final=FIXER_FINAL,
            ),
            skill_repository=skill_repository,
            tools=[fixer_tools[name] for name in fixer_config["tools"]],
            guardrails=fixer_guardrails,
            response_parsers=[OpenAIResponseParser()],
            num_iterations=fixer_config["max_iterations"],
            opts={key: value for key, value in fixer_provider.items() if key not in {"base_url", "api_key", "model"}},
        )

        command = TaskRunCommand(
            researcher_agent=researcher_agent,
            implementer_agent=implementer_agent,
            tester_agent=tester_agent,
            fixer_agent=fixer_agent,
        )

        return command, {
            "task": task,
            "constitution": constitution,
        }
