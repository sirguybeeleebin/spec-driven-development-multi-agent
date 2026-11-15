from __future__ import annotations

import asyncio
from pathlib import Path

import yaml
from openai import AsyncOpenAI

from internal.agent import Agent
from internal.commands import (
    CancelWorkflowCommand,
    ListWorkflowsCommand,
    RunWorkflowCommand,
)
from internal.guardrails import BashGuardrail, WorkspaceGuardrail
from internal.models import Agents, Tools
from internal.parsers import (
    parse_edges,
    parse_gherkin_fqns,
    parse_gherkin_given,
    parse_gherkin_scenario,
    parse_gherkin_scenarios,
    parse_gherkin_then,
    parse_gherkin_when,
    parse_nodes,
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
    parse_task_goal,
    parse_task_id,
)
from internal.promptproviders import (
    FixerAgentPromptProvider,
    ImplementerAgentPromptProvider,
    ResearcherAgentPromptProvider,
    TesterAgentPromptProvider,
)
from internal.prompts import (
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
from internal.repositories import SkillRepository, WorkflowRepository
from internal.responseparsers import OpenAIResponseParser, QwenResponseParser
from internal.tools import (
    AppendTool,
    BashTool,
    LoadSkillTool,
    PatchTool,
    ReadTool,
)


class ListWorkflowsFactory:
    def create_components(
        self,
        args: dict,
        writer: asyncio.StreamWriter,
    ) -> ListWorkflowsCommand:
        root = Path(args["root"])

        return ListWorkflowsCommand(
            repository=WorkflowRepository(root=root),
            writer=writer,
        )

    def create_inputs(self, args: dict) -> dict:
        return {}


class CancelWorkflowFactory:
    def create_components(
        self,
        args: dict,
        writer: asyncio.StreamWriter,
    ) -> CancelWorkflowCommand:
        return CancelWorkflowCommand(
            writer=writer,
        )

    def create_inputs(self, args: dict) -> dict:
        return {
            "execution_id": args["execution_id"],
        }


class RunWorkflowFactory:
    def create_components(
        self,
        args: dict,
        writer: asyncio.StreamWriter,
    ) -> RunWorkflowCommand:
        root = Path(args["root"])

        config = yaml.safe_load(
            (root / "AGENT.yaml").read_text(encoding="utf-8"),
        )
        agents_config = config["agents"]

        skill_loader = SkillRepository(root=root)

        def create_client(agent_config: dict):
            provider = agent_config["provider"]

            client = AsyncOpenAI(
                base_url=provider["base_url"],
                api_key=provider["api_key"],
            )

            opts = {key: value for key, value in provider.items() if key not in {"base_url", "api_key", "model"}}

            return client.chat.completions, provider["model"], opts

        def create_tools(agent_config: dict) -> list:
            tools = []

            for tool_name in agent_config.get("tools", []):
                match tool_name:
                    case Tools.BASH:
                        tools.append(BashTool(root=root))
                    case Tools.READ:
                        tools.append(ReadTool(root=root))
                    case Tools.PATCH:
                        tools.append(PatchTool(root=root))
                    case Tools.APPEND:
                        tools.append(AppendTool(root=root))
                    case Tools.LOAD_SKILL:
                        tools.append(LoadSkillTool(loader=skill_loader))

            return tools

        def create_guardrails(agent_config: dict) -> list:
            guardrails = []

            for tool_name in agent_config.get("tools", []):
                match tool_name:
                    case Tools.BASH:
                        guardrails.append(BashGuardrail())
                    case Tools.READ | Tools.PATCH | Tools.APPEND:
                        guardrails.append(
                            WorkspaceGuardrail(root=root),
                        )

            return guardrails

        def create_agent(
            agent_config: dict,
            provider_class: type,
            system_template: str,
            user_template: str,
            final_prompt: str,
        ) -> Agent:
            client, model, opts = create_client(agent_config)

            return Agent(
                client=client,
                model=model,
                opts=opts,
                tools=create_tools(agent_config),
                guardrails=create_guardrails(agent_config),
                prompt_provider=provider_class(
                    system_template=system_template,
                    user_template=user_template,
                    final_prompt=final_prompt,
                ),
                skill_loader=skill_loader,
                response_parsers=[
                    OpenAIResponseParser(),
                    QwenResponseParser(),
                ],
                writer=writer,
                num_iterations=agent_config["max_iterations"],
            )

        researcher_agent = create_agent(
            agents_config[Agents.RESEARCHER],
            ResearcherAgentPromptProvider,
            RESEARCHER_SYSTEM,
            RESEARCHER_USER_TEMPLATE,
            RESEARCHER_FINAL,
        )

        implementer_agent = create_agent(
            agents_config[Agents.IMPLEMENTER],
            ImplementerAgentPromptProvider,
            IMPLEMENTER_SYSTEM,
            IMPLEMENTER_USER_TEMPLATE,
            IMPLEMENTER_FINAL,
        )

        tester_agent = create_agent(
            agents_config[Agents.TESTER],
            TesterAgentPromptProvider,
            TESTER_SYSTEM,
            TESTER_USER_TEMPLATE,
            TESTER_FINAL,
        )

        fixer_agent = create_agent(
            agents_config[Agents.FIXER],
            FixerAgentPromptProvider,
            FIXER_SYSTEM,
            FIXER_USER_TEMPLATE,
            FIXER_FINAL,
        )

        return RunWorkflowCommand(
            researcher_agent=researcher_agent,
            implementer_agent=implementer_agent,
            tester_agent=tester_agent,
            fixer_agent=fixer_agent,
        )

    def create_inputs(self, args: dict) -> dict:
        root = Path(args["root"])
        workflow_id = args["workflow_id"]

        constitution = (root / "AGENT.md").read_text(
            encoding="utf-8",
        )

        workflow = (root / "workflows" / f"{workflow_id}.md").read_text(
            encoding="utf-8",
        )

        tasks = {}

        task_paths = sorted((root / "tasks").glob("*.md"))

        for task_path in task_paths:
            task_text = task_path.read_text(encoding="utf-8")
            task_id = parse_task_id(task_text)

            if task_id in tasks:
                raise ValueError(f"Duplicate task ID: {task_id}")

            participants = []

            for participant in parse_participants(task_text):
                returns = parse_participant_returns(participant)

                participant_data = {
                    "fqn": parse_participant_fqn(participant),
                    "type": parse_participant_type(participant),
                    "description": parse_participant_description(
                        participant,
                    ),
                    "steps": parse_participant_steps(participant),
                    "interface": {
                        "language": parse_participant_interface_language(
                            participant,
                        ),
                        "code": parse_participant_interface_code(
                            participant,
                        ),
                    },
                }

                if returns is not None:
                    participant_data["returns"] = returns

                participants.append(participant_data)

            sequence = {}

            sequence_language = parse_sequence_language(task_text)
            sequence_code = parse_sequence_code(task_text)

            if sequence_language:
                sequence["language"] = sequence_language

            if sequence_code:
                sequence["code"] = sequence_code

            gherkin = []

            for scenario in parse_gherkin_scenarios(task_text):
                gherkin.append(
                    {
                        "scenario": parse_gherkin_scenario(scenario),
                        "fqn": parse_gherkin_fqns(scenario),
                        "given": parse_gherkin_given(scenario),
                        "when": parse_gherkin_when(scenario),
                        "then": parse_gherkin_then(scenario),
                    },
                )

            tasks[task_id] = {
                "id": task_id,
                "goal": parse_task_goal(task_text),
                "participants": participants,
                "sequence": sequence,
                "gherkin": gherkin,
            }

        graph = {
            "nodes": parse_nodes(workflow),
            "edges": parse_edges(workflow),
        }

        return {
            "root": str(root),
            "constitution": constitution,
            "tasks": tasks,
            "graph": graph,
        }
