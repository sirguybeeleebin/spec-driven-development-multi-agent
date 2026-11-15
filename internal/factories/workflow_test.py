from __future__ import annotations

from pathlib import Path
from unittest.mock import Mock

import pytest
import yaml

import internal.factories.workflow as workflow_module
from internal.models import Agents, Tools


def create_args(**kwargs: str) -> list[dict[str, str]]:
    return [{"key": key, "value": value} for key, value in kwargs.items()]


def create_agent_config(
    tools: list[str] | None = None,
) -> dict:
    return {
        "provider": {
            "base_url": "https://example.com/v1",
            "api_key": "test-api-key",
            "model": "test-model",
            "temperature": 0.2,
        },
        "max_iterations": 5,
        "tools": tools or [],
    }


def create_workflow_config(
    tools: list[str] | None = None,
) -> dict:
    return {
        "agents": {
            Agents.RESEARCHER.value: create_agent_config(tools),
            Agents.IMPLEMENTER.value: create_agent_config(tools),
            Agents.TESTER.value: create_agent_config(tools),
            Agents.FIXER.value: create_agent_config(tools),
        },
    }


def write_workflow_config(root: Path, config: dict) -> None:
    (root / "AGENT.yaml").write_text(
        yaml.safe_dump(config),
        encoding="utf-8",
    )


class TestListWorkflowsFactory:
    def test_create_components(self, tmp_path: Path, monkeypatch):
        writer = Mock()
        repository = Mock()
        command = Mock()

        repository_constructor = Mock(return_value=repository)
        command_constructor = Mock(return_value=command)

        monkeypatch.setattr(
            workflow_module,
            "WorkflowRepository",
            repository_constructor,
        )
        monkeypatch.setattr(
            workflow_module,
            "ListWorkflowsCommand",
            command_constructor,
        )

        factory = workflow_module.ListWorkflowsFactory()

        result = factory.create_components(
            create_args(root=str(tmp_path)),
            writer,
        )

        assert result is command

        repository_constructor.assert_called_once_with(root=tmp_path)
        command_constructor.assert_called_once_with(
            repository=repository,
            writer=writer,
        )

    def test_create_inputs(self):
        factory = workflow_module.ListWorkflowsFactory()

        assert factory.create_inputs([]) == {}


class TestCancelWorkflowFactory:
    def test_create_components(self, monkeypatch):
        writer = Mock()
        command = Mock()
        command_constructor = Mock(return_value=command)

        monkeypatch.setattr(
            workflow_module,
            "CancelWorkflowCommand",
            command_constructor,
        )

        factory = workflow_module.CancelWorkflowFactory()

        result = factory.create_components([], writer)

        assert result is command
        command_constructor.assert_called_once_with(writer=writer)

    def test_create_inputs(self):
        factory = workflow_module.CancelWorkflowFactory()

        result = factory.create_inputs(
            create_args(execution_id="execution-123"),
        )

        assert result == {
            "execution_id": "execution-123",
        }


class TestRunWorkflowFactory:
    def test_create_components_creates_four_agents(
        self,
        tmp_path: Path,
        monkeypatch,
    ):
        write_workflow_config(
            tmp_path,
            create_workflow_config(),
        )

        clients = [Mock(chat=Mock(completions=Mock())) for _ in range(4)]
        agents = [Mock() for _ in range(4)]
        command = Mock()

        openai_constructor = Mock(side_effect=clients)
        agent_constructor = Mock(side_effect=agents)
        command_constructor = Mock(return_value=command)
        skill_repository_constructor = Mock()

        monkeypatch.setattr(
            workflow_module,
            "AsyncOpenAI",
            openai_constructor,
        )
        monkeypatch.setattr(
            workflow_module,
            "Agent",
            agent_constructor,
        )
        monkeypatch.setattr(
            workflow_module,
            "RunWorkflowCommand",
            command_constructor,
        )
        monkeypatch.setattr(
            workflow_module,
            "SkillRepository",
            skill_repository_constructor,
        )

        writer = Mock()
        factory = workflow_module.RunWorkflowFactory()

        result = factory.create_components(
            create_args(root=str(tmp_path)),
            writer,
        )

        assert result is command

        skill_repository_constructor.assert_called_once_with(
            root=tmp_path,
        )

        assert openai_constructor.call_count == 4
        assert agent_constructor.call_count == 4

        for call in openai_constructor.call_args_list:
            assert call.kwargs == {
                "base_url": "https://example.com/v1",
                "api_key": "test-api-key",
            }

        for call, client in zip(
            agent_constructor.call_args_list,
            clients,
            strict=True,
        ):
            assert call.kwargs["client"] is client.chat.completions
            assert call.kwargs["model"] == "test-model"
            assert call.kwargs["opts"] == {"temperature": 0.2}
            assert call.kwargs["tools"] == []
            assert call.kwargs["guardrails"] == []
            assert call.kwargs["writer"] is writer
            assert call.kwargs["num_iterations"] == 5
            assert call.kwargs["skill_loader"] is (skill_repository_constructor.return_value)

            assert len(call.kwargs["response_parsers"]) == 2
            assert isinstance(
                call.kwargs["response_parsers"][0],
                workflow_module.OpenAIResponseParser,
            )
            assert isinstance(
                call.kwargs["response_parsers"][1],
                workflow_module.QwenResponseParser,
            )

        command_constructor.assert_called_once_with(
            researcher_agent=agents[0],
            implementer_agent=agents[1],
            tester_agent=agents[2],
            fixer_agent=agents[3],
        )

    def test_create_components_creates_configured_tools_and_guardrails(
        self,
        tmp_path: Path,
        monkeypatch,
    ):
        configured_tools = [
            Tools.BASH.value,
            Tools.READ.value,
            Tools.PATCH.value,
            Tools.APPEND.value,
            Tools.LOAD_SKILL.value,
        ]

        write_workflow_config(
            tmp_path,
            create_workflow_config(configured_tools),
        )

        agents = [Mock() for _ in range(4)]

        monkeypatch.setattr(
            workflow_module,
            "AsyncOpenAI",
            Mock(
                return_value=Mock(
                    chat=Mock(completions=Mock()),
                ),
            ),
        )
        monkeypatch.setattr(
            workflow_module,
            "Agent",
            Mock(side_effect=agents),
        )
        monkeypatch.setattr(
            workflow_module,
            "RunWorkflowCommand",
            Mock(),
        )

        skill_loader = Mock()
        monkeypatch.setattr(
            workflow_module,
            "SkillRepository",
            Mock(return_value=skill_loader),
        )

        bash_tool = Mock()
        read_tool = Mock()
        patch_tool = Mock()
        append_tool = Mock()
        load_skill_tool = Mock()

        bash_guardrail = Mock()
        workspace_guardrail = Mock()

        monkeypatch.setattr(
            workflow_module,
            "BashTool",
            Mock(return_value=bash_tool),
        )
        monkeypatch.setattr(
            workflow_module,
            "ReadTool",
            Mock(return_value=read_tool),
        )
        monkeypatch.setattr(
            workflow_module,
            "PatchTool",
            Mock(return_value=patch_tool),
        )
        monkeypatch.setattr(
            workflow_module,
            "AppendTool",
            Mock(return_value=append_tool),
        )
        monkeypatch.setattr(
            workflow_module,
            "LoadSkillTool",
            Mock(return_value=load_skill_tool),
        )
        monkeypatch.setattr(
            workflow_module,
            "BashGuardrail",
            Mock(return_value=bash_guardrail),
        )
        monkeypatch.setattr(
            workflow_module,
            "WorkspaceGuardrail",
            Mock(return_value=workspace_guardrail),
        )

        factory = workflow_module.RunWorkflowFactory()

        factory.create_components(
            create_args(root=str(tmp_path)),
            Mock(),
        )

        for _ in agents:
            pass

        for call in workflow_module.Agent.call_args_list:
            assert call.kwargs["tools"] == [
                bash_tool,
                read_tool,
                patch_tool,
                append_tool,
                load_skill_tool,
            ]
            assert call.kwargs["guardrails"] == [
                bash_guardrail,
                workspace_guardrail,
                workspace_guardrail,
                workspace_guardrail,
            ]

        workflow_module.BashTool.assert_called_with(root=tmp_path)
        workflow_module.ReadTool.assert_called_with(root=tmp_path)
        workflow_module.PatchTool.assert_called_with(root=tmp_path)
        workflow_module.AppendTool.assert_called_with(root=tmp_path)
        workflow_module.LoadSkillTool.assert_called_with(
            loader=skill_loader,
        )

        workflow_module.BashGuardrail.assert_called_with()
        workflow_module.WorkspaceGuardrail.assert_called_with(
            root=tmp_path,
        )

    def test_create_components_without_tools(
        self,
        tmp_path: Path,
        monkeypatch,
    ):
        write_workflow_config(
            tmp_path,
            create_workflow_config(),
        )

        agents = [Mock() for _ in range(4)]

        monkeypatch.setattr(
            workflow_module,
            "AsyncOpenAI",
            Mock(
                return_value=Mock(
                    chat=Mock(completions=Mock()),
                ),
            ),
        )
        monkeypatch.setattr(
            workflow_module,
            "Agent",
            Mock(side_effect=agents),
        )
        monkeypatch.setattr(
            workflow_module,
            "RunWorkflowCommand",
            Mock(),
        )

        factory = workflow_module.RunWorkflowFactory()

        factory.create_components(
            create_args(root=str(tmp_path)),
            Mock(),
        )

        for call in workflow_module.Agent.call_args_list:
            assert call.kwargs["tools"] == []
            assert call.kwargs["guardrails"] == []

    def test_create_components_uses_agent_specific_prompt_providers(
        self,
        tmp_path: Path,
        monkeypatch,
    ):
        write_workflow_config(
            tmp_path,
            create_workflow_config(),
        )

        agents = [Mock() for _ in range(4)]

        monkeypatch.setattr(
            workflow_module,
            "AsyncOpenAI",
            Mock(
                return_value=Mock(
                    chat=Mock(completions=Mock()),
                ),
            ),
        )
        monkeypatch.setattr(
            workflow_module,
            "Agent",
            Mock(side_effect=agents),
        )
        monkeypatch.setattr(
            workflow_module,
            "RunWorkflowCommand",
            Mock(),
        )

        factory = workflow_module.RunWorkflowFactory()

        factory.create_components(
            create_args(root=str(tmp_path)),
            Mock(),
        )

        expected_providers = [
            workflow_module.ResearcherAgentPromptProvider,
            workflow_module.ImplementerAgentPromptProvider,
            workflow_module.TesterAgentPromptProvider,
            workflow_module.FixerAgentPromptProvider,
        ]

        for call, provider_class in zip(
            workflow_module.Agent.call_args_list,
            expected_providers,
            strict=True,
        ):
            assert isinstance(
                call.kwargs["prompt_provider"],
                provider_class,
            )

    def test_create_components_reads_agent_configuration(
        self,
        tmp_path: Path,
        monkeypatch,
    ):
        config = create_workflow_config()

        config["agents"][Agents.RESEARCHER.value]["provider"]["top_p"] = 0.8

        write_workflow_config(tmp_path, config)

        monkeypatch.setattr(
            workflow_module,
            "AsyncOpenAI",
            Mock(
                return_value=Mock(
                    chat=Mock(completions=Mock()),
                ),
            ),
        )
        monkeypatch.setattr(
            workflow_module,
            "Agent",
            Mock(side_effect=[Mock() for _ in range(4)]),
        )
        monkeypatch.setattr(
            workflow_module,
            "RunWorkflowCommand",
            Mock(),
        )

        factory = workflow_module.RunWorkflowFactory()

        factory.create_components(
            create_args(root=str(tmp_path)),
            Mock(),
        )

        calls = workflow_module.Agent.call_args_list

        assert calls[0].kwargs["opts"] == {
            "temperature": 0.2,
            "top_p": 0.8,
        }
        assert calls[1].kwargs["opts"] == {
            "temperature": 0.2,
        }

    def test_create_inputs_reads_constitution_and_workflow(
        self,
        tmp_path: Path,
        monkeypatch,
    ):
        (tmp_path / "AGENT.md").write_text(
            "Project constitution",
            encoding="utf-8",
        )

        workflows_path = tmp_path / "workflows"
        workflows_path.mkdir()

        (workflows_path / "example.md").write_text(
            "Workflow definition",
            encoding="utf-8",
        )

        tasks_path = tmp_path / "tasks"
        tasks_path.mkdir()

        (tasks_path / "example.md").write_text(
            "Task definition",
            encoding="utf-8",
        )

        self.patch_task_parsers(monkeypatch)

        factory = workflow_module.RunWorkflowFactory()

        result = factory.create_inputs(
            create_args(
                root=str(tmp_path),
                workflow_id="example",
            ),
        )

        assert result == {
            "root": str(tmp_path),
            "constitution": "Project constitution",
            "tasks": {
                "example": {
                    "id": "example",
                    "goal": "Implement example",
                    "participants": [
                        {
                            "fqn": "package.Example",
                            "type": "class",
                            "description": "Example participant",
                            "steps": ["step one"],
                            "interface": {
                                "language": "python",
                                "code": "class Example: ...",
                            },
                            "returns": "None",
                        },
                    ],
                    "sequence": {
                        "language": "mermaid",
                        "code": "A->>B: example",
                    },
                    "gherkin": [
                        {
                            "scenario": "Example scenario",
                            "fqn": "example.scenario",
                            "given": "given condition",
                            "when": "when action",
                            "then": "then result",
                        },
                    ],
                },
            },
            "graph": {
                "nodes": ["example"],
                "edges": [],
            },
        }

    def test_create_inputs_omits_optional_participant_returns(
        self,
        tmp_path: Path,
        monkeypatch,
    ):
        self.create_input_files(tmp_path)
        self.patch_task_parsers(
            monkeypatch,
            returns=None,
        )

        factory = workflow_module.RunWorkflowFactory()

        result = factory.create_inputs(
            create_args(
                root=str(tmp_path),
                workflow_id="example",
            ),
        )

        participant = result["tasks"]["example"]["participants"][0]

        assert "returns" not in participant

    def test_create_inputs_omits_empty_sequence_fields(
        self,
        tmp_path: Path,
        monkeypatch,
    ):
        self.create_input_files(tmp_path)
        self.patch_task_parsers(
            monkeypatch,
            sequence_language=None,
            sequence_code=None,
        )

        factory = workflow_module.RunWorkflowFactory()

        result = factory.create_inputs(
            create_args(
                root=str(tmp_path),
                workflow_id="example",
            ),
        )

        assert result["tasks"]["example"]["sequence"] == {}

    def test_create_inputs_rejects_duplicate_task_ids(
        self,
        tmp_path: Path,
        monkeypatch,
    ):
        self.create_input_files(tmp_path)

        (tmp_path / "tasks" / "second.md").write_text(
            "Second task",
            encoding="utf-8",
        )

        monkeypatch.setattr(
            workflow_module,
            "parse_task_id",
            Mock(return_value="duplicate"),
        )

        factory = workflow_module.RunWorkflowFactory()

        with pytest.raises(
            ValueError,
            match="Duplicate task ID: duplicate",
        ):
            factory.create_inputs(
                create_args(
                    root=str(tmp_path),
                    workflow_id="example",
                ),
            )

    @staticmethod
    def create_input_files(root: Path) -> None:
        (root / "AGENT.md").write_text(
            "Project constitution",
            encoding="utf-8",
        )

        workflows_path = root / "workflows"
        workflows_path.mkdir(exist_ok=True)

        (workflows_path / "example.md").write_text(
            "Workflow definition",
            encoding="utf-8",
        )

        tasks_path = root / "tasks"
        tasks_path.mkdir(exist_ok=True)

        (tasks_path / "example.md").write_text(
            "Task definition",
            encoding="utf-8",
        )

    @staticmethod
    def patch_task_parsers(
        monkeypatch,
        *,
        returns: str | None = "None",
        sequence_language: str | None = "mermaid",
        sequence_code: str | None = "A->>B: example",
    ) -> None:
        parser_results = {
            "parse_task_id": "example",
            "parse_task_goal": "Implement example",
            "parse_participants": ["participant"],
            "parse_participant_fqn": "package.Example",
            "parse_participant_type": "class",
            "parse_participant_description": "Example participant",
            "parse_participant_steps": ["step one"],
            "parse_participant_interface_language": "python",
            "parse_participant_interface_code": "class Example: ...",
            "parse_participant_returns": returns,
            "parse_sequence_language": sequence_language,
            "parse_sequence_code": sequence_code,
            "parse_gherkin_scenarios": ["scenario"],
            "parse_gherkin_scenario": "Example scenario",
            "parse_gherkin_fqns": "example.scenario",
            "parse_gherkin_given": "given condition",
            "parse_gherkin_when": "when action",
            "parse_gherkin_then": "then result",
            "parse_nodes": ["example"],
            "parse_edges": [],
        }

        for parser_name, value in parser_results.items():
            monkeypatch.setattr(
                workflow_module,
                parser_name,
                Mock(return_value=value),
            )
