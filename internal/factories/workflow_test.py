from pathlib import Path
from unittest.mock import DEFAULT, call, patch

import pytest
import yaml

from internal.factories.workflow import WorkflowFactory
from internal.models import Agents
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


def create_agent_config(name: str, tools: list[str] | None = None) -> dict:
    return {
        "provider": {
            "base_url": f"http://{name}:8080/v1",
            "api_key": f"{name}-api-key",
            "model": f"{name}-model",
            "temperature": 0.6,
            "top_p": 0.95,
            "presence_penalty": 0.0,
        },
        "prompts": {
            "system": f"{name} system prompt",
            "user_template": f"{name} user template",
            "final": f"{name} final prompt",
        },
        "tools": tools or [],
        "skills": [],
        "max_iterations": 10,
    }


def create_config(tools: list[str] | None = None) -> dict:
    return {
        "agents": {
            "researcher": create_agent_config("ResearcherAgent", tools),
            "implementer": create_agent_config("ImplementerAgent", tools),
            "tester": create_agent_config("TesterAgent", tools),
            "fixer": create_agent_config("FixerAgent", tools),
        }
    }


def write_config(root: Path, config: dict) -> None:
    (root / "AGENT.yaml").write_text(
        yaml.safe_dump(config),
        encoding="utf-8",
    )


def patch_workflow_factory():
    return patch.multiple(
        "internal.factories.workflow",
        OpenAI=DEFAULT,
        LLMClient=DEFAULT,
        OpenAIResponseParser=DEFAULT,
        QwenResponseParser=DEFAULT,
        ResearcherAgent=DEFAULT,
        ImplementerAgent=DEFAULT,
        TesterAgent=DEFAULT,
        FixerAgent=DEFAULT,
        ResearcherAgentPromptProvider=DEFAULT,
        ImplementerAgentPromptProvider=DEFAULT,
        TesterAgentPromptProvider=DEFAULT,
        FixerAgentPromptProvider=DEFAULT,
        BashGuardrail=DEFAULT,
        WorkspaceGuardrail=DEFAULT,
        BashTool=DEFAULT,
        ReadTool=DEFAULT,
        PatchTool=DEFAULT,
        AppendTool=DEFAULT,
        LoadSkillTool=DEFAULT,
        RunWorkflowCommand=DEFAULT,
        TaskIDParser=DEFAULT,
        TaskGoalParser=DEFAULT,
        ParticipantsParser=DEFAULT,
        ParticipantFQNParser=DEFAULT,
        ParticipantTypeParser=DEFAULT,
        ParticipantDescriptionParser=DEFAULT,
        ParticipantStepsParser=DEFAULT,
        ParticipantReturnsParser=DEFAULT,
        ParticipantInterfaceLanguageParser=DEFAULT,
        ParticipantInterfaceCodeParser=DEFAULT,
        SequenceLanguageParser=DEFAULT,
        SequenceCodeParser=DEFAULT,
        GherkinScenariosParser=DEFAULT,
        GherkinScenarioParser=DEFAULT,
        GherkinFQNsParser=DEFAULT,
        GherkinGivenParser=DEFAULT,
        GherkinWhenParser=DEFAULT,
        GherkinThenParser=DEFAULT,
        NodesParser=DEFAULT,
        EdgesParser=DEFAULT,
        TaskBuilder=DEFAULT,
        GraphBuilder=DEFAULT,
        ProjectTree=DEFAULT,
    )


def test_create_command_creates_all_agents_and_dependencies(tmp_path):
    config = create_config(["bash", "read", "patch", "append", "load_skill", "unknown"])
    write_config(tmp_path, config)

    with patch_workflow_factory() as mocks:
        result = WorkflowFactory().create_command({"root": str(tmp_path)})

    assert mocks["OpenAI"].call_count == 4
    assert mocks["LLMClient"].call_count == 4
    assert mocks["OpenAIResponseParser"].call_count == 4
    assert mocks["QwenResponseParser"].call_count == 4

    agent_configs = [
        Agents.RESEARCHJER,
        Agents.IMPLEMENTER,
        Agents.TESTER,
        Agents.FIXER,
    ]

    for agent_key in agent_configs:
        agent_config = config["agents"][agent_key.value]

        mocks["OpenAI"].assert_any_call(
            base_url=agent_config["provider"]["base_url"],
            api_key=agent_config["provider"]["api_key"],
        )

        mocks["LLMClient"].assert_any_call(
            client=mocks["OpenAI"].return_value,
            model=agent_config["provider"]["model"],
            opts={
                "temperature": 0.6,
                "top_p": 0.95,
                "presence_penalty": 0.0,
            },
            response_parsers=[
                mocks["OpenAIResponseParser"].return_value,
                mocks["QwenResponseParser"].return_value,
            ],
        )

    agent_provider_pairs = [
        (
            "ResearcherAgent",
            "ResearcherAgentPromptProvider",
            RESEARCHER_SYSTEM,
            RESEARCHER_USER_TEMPLATE,
            RESEARCHER_FINAL,
        ),
        (
            "ImplementerAgent",
            "ImplementerAgentPromptProvider",
            IMPLEMENTER_SYSTEM,
            IMPLEMENTER_USER_TEMPLATE,
            IMPLEMENTER_FINAL,
        ),
        (
            "TesterAgent",
            "TesterAgentPromptProvider",
            TESTER_SYSTEM,
            TESTER_USER_TEMPLATE,
            TESTER_FINAL,
        ),
        (
            "FixerAgent",
            "FixerAgentPromptProvider",
            FIXER_SYSTEM,
            FIXER_USER_TEMPLATE,
            FIXER_FINAL,
        ),
    ]

    for (
        agent_class,
        provider_class,
        system_template,
        user_template,
        final_prompt,
    ) in agent_provider_pairs:
        mocks[provider_class].assert_called_once_with(
            system_template=system_template,
            user_template=user_template,
            final_prompt=final_prompt,
        )

        mocks[agent_class].assert_called_once_with(
            llm=mocks["LLMClient"].return_value,
            tools=[
                mocks["BashTool"].return_value,
                mocks["ReadTool"].return_value,
                mocks["PatchTool"].return_value,
                mocks["AppendTool"].return_value,
                mocks["LoadSkillTool"].return_value,
            ],
            guardrails=[
                mocks["BashGuardrail"].return_value,
                mocks["WorkspaceGuardrail"].return_value,
                mocks["WorkspaceGuardrail"].return_value,
                mocks["WorkspaceGuardrail"].return_value,
            ],
            prompt_provider=mocks[provider_class].return_value,
            num_iterations=10,
        )

    assert mocks["BashTool"].call_count == 4
    assert mocks["ReadTool"].call_count == 4
    assert mocks["PatchTool"].call_count == 4
    assert mocks["AppendTool"].call_count == 4
    assert mocks["LoadSkillTool"].call_count == 4

    assert mocks["BashGuardrail"].call_count == 4
    assert mocks["WorkspaceGuardrail"].call_count == 12

    parser_names = [
        "TaskIDParser",
        "TaskGoalParser",
        "ParticipantsParser",
        "ParticipantFQNParser",
        "ParticipantTypeParser",
        "ParticipantDescriptionParser",
        "ParticipantStepsParser",
        "ParticipantReturnsParser",
        "ParticipantInterfaceLanguageParser",
        "ParticipantInterfaceCodeParser",
        "SequenceLanguageParser",
        "SequenceCodeParser",
        "GherkinScenariosParser",
        "GherkinScenarioParser",
        "GherkinFQNsParser",
        "GherkinGivenParser",
        "GherkinWhenParser",
        "GherkinThenParser",
        "NodesParser",
        "EdgesParser",
        "TaskBuilder",
        "GraphBuilder",
    ]

    for parser_name in parser_names:
        mocks[parser_name].assert_called_once_with()

    mocks["ProjectTree"].assert_called_once_with(tmp_path)

    mocks["RunWorkflowCommand"].assert_called_once_with(
        task_id_parser=mocks["TaskIDParser"].return_value,
        task_goal_parser=mocks["TaskGoalParser"].return_value,
        participants_parser=mocks["ParticipantsParser"].return_value,
        participant_fqn_parser=mocks["ParticipantFQNParser"].return_value,
        participant_type_parser=mocks["ParticipantTypeParser"].return_value,
        participant_description_parser=mocks["ParticipantDescriptionParser"].return_value,
        participant_steps_parser=mocks["ParticipantStepsParser"].return_value,
        participant_returns_parser=mocks["ParticipantReturnsParser"].return_value,
        participant_interface_language_parser=mocks["ParticipantInterfaceLanguageParser"].return_value,
        participant_interface_code_parser=mocks["ParticipantInterfaceCodeParser"].return_value,
        sequence_language_parser=mocks["SequenceLanguageParser"].return_value,
        sequence_code_parser=mocks["SequenceCodeParser"].return_value,
        gherkin_scenarios_parser=mocks["GherkinScenariosParser"].return_value,
        gherkin_scenario_parser=mocks["GherkinScenarioParser"].return_value,
        gherkin_fqns_parser=mocks["GherkinFQNsParser"].return_value,
        gherkin_given_parser=mocks["GherkinGivenParser"].return_value,
        gherkin_when_parser=mocks["GherkinWhenParser"].return_value,
        gherkin_then_parser=mocks["GherkinThenParser"].return_value,
        graph_nodes_parser=mocks["NodesParser"].return_value,
        graph_edges_parser=mocks["EdgesParser"].return_value,
        task_builder=mocks["TaskBuilder"].return_value,
        graph_builder=mocks["GraphBuilder"].return_value,
        project_tree=mocks["ProjectTree"].return_value,
        researcher_agent=mocks["ResearcherAgent"].return_value,
        implementer_agent=mocks["ImplementerAgent"].return_value,
        tester_agent=mocks["TesterAgent"].return_value,
        fixer_agent=mocks["FixerAgent"].return_value,
    )

    assert result is mocks["RunWorkflowCommand"].return_value


def test_create_command_creates_agents_without_tools(tmp_path):
    write_config(tmp_path, create_config())

    with patch_workflow_factory() as mocks:
        WorkflowFactory().create_command({"root": str(tmp_path)})

    for agent_class in (
        "ResearcherAgent",
        "ImplementerAgent",
        "TesterAgent",
        "FixerAgent",
    ):
        mocks[agent_class].assert_called_once()
        assert mocks[agent_class].call_args.kwargs["tools"] == []
        assert mocks[agent_class].call_args.kwargs["guardrails"] == []

    mocks["BashTool"].assert_not_called()
    mocks["ReadTool"].assert_not_called()
    mocks["PatchTool"].assert_not_called()
    mocks["AppendTool"].assert_not_called()
    mocks["LoadSkillTool"].assert_not_called()
    mocks["BashGuardrail"].assert_not_called()
    mocks["WorkspaceGuardrail"].assert_not_called()


def test_create_command_creates_only_configured_tools_and_guardrails(tmp_path):
    write_config(tmp_path, create_config(["read", "load_skill"]))

    with patch_workflow_factory() as mocks:
        WorkflowFactory().create_command({"root": str(tmp_path)})

    assert mocks["ReadTool"].call_count == 4
    assert mocks["LoadSkillTool"].call_count == 4

    mocks["BashTool"].assert_not_called()
    mocks["PatchTool"].assert_not_called()
    mocks["AppendTool"].assert_not_called()
    mocks["BashGuardrail"].assert_not_called()

    assert mocks["WorkspaceGuardrail"].call_count == 4
    mocks["WorkspaceGuardrail"].assert_has_calls([call(root=tmp_path)] * 4)

    for agent_class in (
        "ResearcherAgent",
        "ImplementerAgent",
        "TesterAgent",
        "FixerAgent",
    ):
        assert mocks[agent_class].call_args.kwargs["tools"] == [
            mocks["ReadTool"].return_value,
            mocks["LoadSkillTool"].return_value,
        ]
        assert mocks[agent_class].call_args.kwargs["guardrails"] == [
            mocks["WorkspaceGuardrail"].return_value,
        ]


def test_create_command_raises_file_not_found_error_when_config_is_missing(
    tmp_path,
):
    with patch("internal.factories.workflow.OpenAI") as openai_class:
        with pytest.raises(FileNotFoundError):
            WorkflowFactory().create_command({"root": str(tmp_path)})

    openai_class.assert_not_called()


def test_create_command_input_reads_constitution_tasks_graph_and_skills(
    tmp_path,
):
    config = create_config()
    config["agents"]["researcher"]["skills"] = ["research-skill"]
    config["agents"]["implementer"]["skills"] = ["implement-skill"]
    config["agents"]["tester"]["skills"] = ["tester-skill"]
    config["agents"]["fixer"]["skills"] = ["fixer-skill"]

    write_config(tmp_path, config)

    (tmp_path / "AGENT.md").write_text(
        "Project constitution",
        encoding="utf-8",
    )

    tasks_dir = tmp_path / "tasks"
    tasks_dir.mkdir()

    (tasks_dir / "002_get_user.md").write_text(
        "Second task",
        encoding="utf-8",
    )
    (tasks_dir / "001_create_user.md").write_text(
        "First task",
        encoding="utf-8",
    )

    workflows_dir = tmp_path / "workflows"
    workflows_dir.mkdir()
    (workflows_dir / "users.md").write_text(
        "Workflow graph",
        encoding="utf-8",
    )

    skill_contents = {
        "research-skill": "Research skill content",
        "implement-skill": "Implementer skill content",
        "tester-skill": "Tester skill content",
        "fixer-skill": "Fixer skill content",
    }

    for skill_name, content in skill_contents.items():
        skill_dir = tmp_path / "skills" / skill_name
        skill_dir.mkdir(parents=True)
        (skill_dir / "SKILL.md").write_text(
            content,
            encoding="utf-8",
        )

    with patch(
        "internal.factories.workflow.parse_skill",
        side_effect=lambda content: {"content": content},
    ) as parse_skill:
        result = WorkflowFactory().create_command_input(
            {
                "root": str(tmp_path),
                "args": {
                    "workflow_id": "users",
                },
            }
        )

    assert result == {
        "constitution": "Project constitution",
        "tasks": [
            "First task",
            "Second task",
        ],
        "graph": "Workflow graph",
        "skills": {
            Agents.RESEARCHJER: [
                {"content": "Research skill content"},
            ],
            Agents.IMPLEMENTER: [
                {"content": "Implementer skill content"},
            ],
            Agents.TESTER: [
                {"content": "Tester skill content"},
            ],
            Agents.FIXER: [
                {"content": "Fixer skill content"},
            ],
        },
    }

    assert parse_skill.call_count == 4
    assert parse_skill.call_args_list == [
        call("Research skill content"),
        call("Implementer skill content"),
        call("Tester skill content"),
        call("Fixer skill content"),
    ]


def test_create_command_input_returns_empty_skills_when_none_are_configured(
    tmp_path,
):
    write_config(tmp_path, create_config())

    (tmp_path / "AGENT.md").write_text(
        "Project constitution",
        encoding="utf-8",
    )

    tasks_dir = tmp_path / "tasks"
    tasks_dir.mkdir()
    (tasks_dir / "001_create_user.md").write_text(
        "Task content",
        encoding="utf-8",
    )

    workflows_dir = tmp_path / "workflows"
    workflows_dir.mkdir()
    (workflows_dir / "users.md").write_text(
        "Workflow graph",
        encoding="utf-8",
    )

    with patch("internal.factories.workflow.parse_skill") as parse_skill:
        result = WorkflowFactory().create_command_input(
            {
                "root": str(tmp_path),
                "args": {
                    "workflow_id": "users",
                },
            }
        )

    assert result == {
        "constitution": "Project constitution",
        "tasks": ["Task content"],
        "graph": "Workflow graph",
        "skills": {
            Agents.RESEARCHJER: [],
            Agents.IMPLEMENTER: [],
            Agents.TESTER: [],
            Agents.FIXER: [],
        },
    }

    parse_skill.assert_not_called()


def test_create_command_input_returns_empty_tasks_when_tasks_directory_is_empty(
    tmp_path,
):
    write_config(tmp_path, create_config())

    (tmp_path / "AGENT.md").write_text(
        "Project constitution",
        encoding="utf-8",
    )

    (tmp_path / "tasks").mkdir()

    workflows_dir = tmp_path / "workflows"
    workflows_dir.mkdir()
    (workflows_dir / "users.md").write_text(
        "Workflow graph",
        encoding="utf-8",
    )

    result = WorkflowFactory().create_command_input(
        {
            "root": str(tmp_path),
            "args": {
                "workflow_id": "users",
            },
        }
    )

    assert result == {
        "constitution": "Project constitution",
        "tasks": [],
        "graph": "Workflow graph",
        "skills": {
            Agents.RESEARCHJER: [],
            Agents.IMPLEMENTER: [],
            Agents.TESTER: [],
            Agents.FIXER: [],
        },
    }


def test_create_command_input_does_not_modify_input_data(tmp_path):
    write_config(tmp_path, create_config())

    (tmp_path / "AGENT.md").write_text(
        "Project constitution",
        encoding="utf-8",
    )

    tasks_dir = tmp_path / "tasks"
    tasks_dir.mkdir()
    (tasks_dir / "001_create_user.md").write_text(
        "Task content",
        encoding="utf-8",
    )

    workflows_dir = tmp_path / "workflows"
    workflows_dir.mkdir()
    (workflows_dir / "users.md").write_text(
        "Workflow graph",
        encoding="utf-8",
    )

    data = {
        "root": str(tmp_path),
        "args": {
            "workflow_id": "users",
        },
    }
    original_data = {
        "root": data["root"],
        "args": data["args"].copy(),
    }

    with patch("internal.factories.workflow.parse_skill"):
        WorkflowFactory().create_command_input(data)

    assert data == original_data


def test_create_command_input_raises_key_error_when_workflow_id_is_missing(
    tmp_path,
):
    with pytest.raises(KeyError, match="workflow_id"):
        WorkflowFactory().create_command_input(
            {
                "root": str(tmp_path),
                "args": {},
            }
        )


def test_create_command_input_raises_file_not_found_error_when_workflow_is_missing(
    tmp_path,
):
    write_config(tmp_path, create_config())

    (tmp_path / "AGENT.md").write_text(
        "Project constitution",
        encoding="utf-8",
    )

    (tmp_path / "tasks").mkdir()
    (tmp_path / "workflows").mkdir()

    with pytest.raises(FileNotFoundError):
        WorkflowFactory().create_command_input(
            {
                "root": str(tmp_path),
                "args": {
                    "workflow_id": "missing",
                },
            }
        )
