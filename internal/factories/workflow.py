from pathlib import Path

import yaml
from openai import OpenAI

from internal.agents import FixerAgent, ImplementerAgent, ResearcherAgent, TesterAgent
from internal.builders import GraphBuilder, TaskBuilder
from internal.commands import RunWorkflowCommand
from internal.fs import ProjectTree
from internal.guardrails import BashGuardrail, WorkspaceGuardrail
from internal.llm import LLMClient
from internal.llm.responseparsers import OpenAIResponseParser, QwenResponseParser
from internal.models import Agents
from internal.parsers import (
    EdgesParser,
    GherkinFQNsParser,
    GherkinGivenParser,
    GherkinScenarioParser,
    GherkinScenariosParser,
    GherkinThenParser,
    GherkinWhenParser,
    NodesParser,
    ParticipantDescriptionParser,
    ParticipantFQNParser,
    ParticipantInterfaceCodeParser,
    ParticipantInterfaceLanguageParser,
    ParticipantReturnsParser,
    ParticipantsParser,
    ParticipantStepsParser,
    ParticipantTypeParser,
    SequenceCodeParser,
    SequenceLanguageParser,
    TaskGoalParser,
    TaskIDParser,
    parse_skill,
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
from internal.tools import AppendTool, BashTool, LoadSkillTool, PatchTool, ReadTool


class WorkflowFactory:
    def create_command(self, data: dict) -> RunWorkflowCommand:
        root = Path(data["root"])

        config = yaml.safe_load(
            (root / "AGENT.yaml").read_text(encoding="utf-8"),
        )
        agents_config = config["agents"]

        def create_llm(agent_config: dict) -> LLMClient:
            provider = agent_config["provider"]

            client = OpenAI(
                base_url=provider["base_url"],
                api_key=provider["api_key"],
            )

            return LLMClient(
                client=client,
                model=provider["model"],
                opts={key: value for key, value in provider.items() if key not in {"base_url", "api_key", "model"}},
                response_parsers=[
                    OpenAIResponseParser(),
                    QwenResponseParser(),
                ],
            )

        def create_tools(agent_config: dict) -> list:
            tools = []

            for tool_name in agent_config.get("tools", []):
                if tool_name == "bash":
                    tools.append(BashTool(root=root))
                elif tool_name == "read":
                    tools.append(ReadTool(root=root))
                elif tool_name == "patch":
                    tools.append(PatchTool(root=root))
                elif tool_name == "append":
                    tools.append(AppendTool(root=root))
                elif tool_name == "load_skill":
                    tools.append(LoadSkillTool(root=root))

            return tools

        def create_guardrails(agent_config: dict) -> list:
            guardrails = []

            for tool_name in agent_config.get("tools", []):
                if tool_name == "bash":
                    guardrails.append(BashGuardrail())
                if tool_name in {"read", "patch", "append"}:
                    guardrails.append(WorkspaceGuardrail(root=root))

            return guardrails

        def create_prompt_provider(
            provider_class: type,
            system_template: str,
            user_template: str,
            final_prompt: str,
        ):
            return provider_class(
                system_template=system_template,
                user_template=user_template,
                final_prompt=final_prompt,
            )

        researcher_agent_config = agents_config[Agents.RESEARCHJER]
        implementer_agent_config = agents_config[Agents.IMPLEMENTER]
        tester_agent_config = agents_config[Agents.TESTER]
        fixer_agent_config = agents_config[Agents.FIXER]

        researcher_agent = ResearcherAgent(
            llm=create_llm(researcher_agent_config),
            tools=create_tools(researcher_agent_config),
            guardrails=create_guardrails(researcher_agent_config),
            prompt_provider=create_prompt_provider(
                ResearcherAgentPromptProvider,
                RESEARCHER_SYSTEM,
                RESEARCHER_USER_TEMPLATE,
                RESEARCHER_FINAL,
            ),
            num_iterations=researcher_agent_config["max_iterations"],
        )

        implementer_agent = ImplementerAgent(
            llm=create_llm(implementer_agent_config),
            tools=create_tools(implementer_agent_config),
            guardrails=create_guardrails(implementer_agent_config),
            prompt_provider=create_prompt_provider(
                ImplementerAgentPromptProvider,
                IMPLEMENTER_SYSTEM,
                IMPLEMENTER_USER_TEMPLATE,
                IMPLEMENTER_FINAL,
            ),
            num_iterations=implementer_agent_config["max_iterations"],
        )

        tester_agent = TesterAgent(
            llm=create_llm(tester_agent_config),
            tools=create_tools(tester_agent_config),
            guardrails=create_guardrails(tester_agent_config),
            prompt_provider=create_prompt_provider(
                TesterAgentPromptProvider,
                TESTER_SYSTEM,
                TESTER_USER_TEMPLATE,
                TESTER_FINAL,
            ),
            num_iterations=tester_agent_config["max_iterations"],
        )

        fixer_agent = FixerAgent(
            llm=create_llm(fixer_agent_config),
            tools=create_tools(fixer_agent_config),
            guardrails=create_guardrails(fixer_agent_config),
            prompt_provider=create_prompt_provider(
                FixerAgentPromptProvider,
                FIXER_SYSTEM,
                FIXER_USER_TEMPLATE,
                FIXER_FINAL,
            ),
            num_iterations=fixer_agent_config["max_iterations"],
        )

        return RunWorkflowCommand(
            task_id_parser=TaskIDParser(),
            task_goal_parser=TaskGoalParser(),
            participants_parser=ParticipantsParser(),
            participant_fqn_parser=ParticipantFQNParser(),
            participant_type_parser=ParticipantTypeParser(),
            participant_description_parser=ParticipantDescriptionParser(),
            participant_steps_parser=ParticipantStepsParser(),
            participant_returns_parser=ParticipantReturnsParser(),
            participant_interface_language_parser=ParticipantInterfaceLanguageParser(),
            participant_interface_code_parser=ParticipantInterfaceCodeParser(),
            sequence_language_parser=SequenceLanguageParser(),
            sequence_code_parser=SequenceCodeParser(),
            gherkin_scenarios_parser=GherkinScenariosParser(),
            gherkin_scenario_parser=GherkinScenarioParser(),
            gherkin_fqns_parser=GherkinFQNsParser(),
            gherkin_given_parser=GherkinGivenParser(),
            gherkin_when_parser=GherkinWhenParser(),
            gherkin_then_parser=GherkinThenParser(),
            graph_nodes_parser=NodesParser(),
            graph_edges_parser=EdgesParser(),
            task_builder=TaskBuilder(),
            graph_builder=GraphBuilder(),
            project_tree=ProjectTree(root),
            researcher_agent=researcher_agent,
            implementer_agent=implementer_agent,
            tester_agent=tester_agent,
            fixer_agent=fixer_agent,
        )

    def create_command_input(self, data: dict) -> dict:
        root = Path(data["root"])
        workflow_id = data["args"]["workflow_id"]

        config = yaml.safe_load(
            (root / "AGENT.yaml").read_text(encoding="utf-8"),
        )
        agents_config = config["agents"]

        skills = {
            agent: [
                parse_skill(
                    (root / "skills" / skill_name / "SKILL.md").read_text(
                        encoding="utf-8",
                    ),
                )
                for skill_name in agents_config[agent].get("skills", [])
            ]
            for agent in (
                Agents.RESEARCHJER,
                Agents.IMPLEMENTER,
                Agents.TESTER,
                Agents.FIXER,
            )
        }

        task_ids = sorted(path.stem for path in (root / "tasks").glob("*.md"))

        tasks = [(root / "tasks" / f"{task_id}.md").read_text(encoding="utf-8") for task_id in task_ids]

        return {
            "constitution": (root / "AGENT.md").read_text(encoding="utf-8"),
            "tasks": tasks,
            "graph": (root / "workflows" / f"{workflow_id}.md").read_text(encoding="utf-8"),
            "skills": skills,
        }
