from __future__ import annotations

import asyncio
from pathlib import Path
from unittest.mock import Mock, call

import pytest

import internal.factories.task as factories


class TestContext:
    def __init__(
        self,
        root: Path,
        args: dict,
        queue: asyncio.Queue,
    ) -> None:
        self._root = root
        self._args = args
        self._queue = queue

    @property
    def root(self) -> Path:
        return self._root

    @property
    def args(self) -> dict:
        return self._args

    @property
    def queue(self) -> asyncio.Queue:
        return self._queue


@pytest.fixture
def root(tmp_path: Path) -> Path:
    return tmp_path


@pytest.fixture
def queue() -> asyncio.Queue:
    return asyncio.Queue()


def test_task_run_factory_creates_command_and_agents(
    monkeypatch: pytest.MonkeyPatch,
    root: Path,
    queue: asyncio.Queue,
) -> None:
    config = {
        "agents": {
            "researcher": {
                "provider": {
                    "base_url": "https://researcher.example.com/v1",
                    "api_key": "researcher-key",
                    "model": "researcher-model",
                    "temperature": 0.1,
                },
                "tools": [
                    factories.Tools.READ.value,
                    factories.Tools.BASH.value,
                ],
                "max_iterations": 5,
            },
            "implementer": {
                "provider": {
                    "base_url": "https://implementer.example.com/v1",
                    "api_key": "implementer-key",
                    "model": "implementer-model",
                    "temperature": 0.2,
                },
                "tools": [
                    factories.Tools.READ.value,
                    factories.Tools.APPEND.value,
                    factories.Tools.PATCH.value,
                    factories.Tools.LOAD_SKILL.value,
                ],
                "max_iterations": 6,
            },
            "tester": {
                "provider": {
                    "base_url": "https://tester.example.com/v1",
                    "api_key": "tester-key",
                    "model": "tester-model",
                    "temperature": 0.3,
                },
                "tools": [
                    factories.Tools.APPEND.value,
                    factories.Tools.LOAD_SKILL.value,
                    factories.Tools.BASH.value,
                    factories.Tools.READ.value,
                ],
                "max_iterations": 7,
            },
            "fixer": {
                "provider": {
                    "base_url": "https://fixer.example.com/v1",
                    "api_key": "fixer-key",
                    "model": "fixer-model",
                    "temperature": 0.4,
                },
                "tools": [
                    factories.Tools.BASH.value,
                    factories.Tools.READ.value,
                    factories.Tools.PATCH.value,
                    factories.Tools.LOAD_SKILL.value,
                ],
                "max_iterations": 8,
            },
        },
    }

    (root / "AGENT.yaml").write_text(
        factories.yaml.safe_dump(config),
        encoding="utf-8",
    )

    skill_repository = Mock()
    researcher_client = Mock()
    implementer_client = Mock()
    tester_client = Mock()
    fixer_client = Mock()

    researcher_agent = Mock()
    implementer_agent = Mock()
    tester_agent = Mock()
    fixer_agent = Mock()

    command = object()

    clients = [
        researcher_client,
        implementer_client,
        tester_client,
        fixer_client,
    ]

    agents = [
        researcher_agent,
        implementer_agent,
        tester_agent,
        fixer_agent,
    ]

    async_openai_constructor = Mock(side_effect=clients)
    llm_client_constructor = Mock(
        side_effect=[Mock() for _ in range(4)],
    )
    skill_repository_constructor = Mock(
        return_value=skill_repository,
    )
    agent_constructor = Mock(side_effect=agents)
    task_repository = Mock()
    constitution_repository = Mock()

    task_repository_constructor = Mock(
        return_value=task_repository,
    )
    constitution_repository_constructor = Mock(
        return_value=constitution_repository,
    )
    task_parser = Mock()
    task_parser_constructor = Mock(return_value=task_parser)
    command_constructor = Mock(return_value=command)

    monkeypatch.setattr(
        factories,
        "AsyncOpenAI",
        async_openai_constructor,
    )
    monkeypatch.setattr(
        factories,
        "LLMClient",
        llm_client_constructor,
    )
    monkeypatch.setattr(
        factories,
        "SkillRepository",
        skill_repository_constructor,
    )
    monkeypatch.setattr(
        factories,
        "Agent",
        agent_constructor,
    )
    monkeypatch.setattr(
        factories,
        "TaskRepository",
        task_repository_constructor,
    )
    monkeypatch.setattr(
        factories,
        "ConstitutionRepository",
        constitution_repository_constructor,
    )
    monkeypatch.setattr(
        factories,
        "TaskParser",
        task_parser_constructor,
    )
    monkeypatch.setattr(
        factories,
        "TaskRunCommand",
        command_constructor,
    )

    context = TestContext(
        root=root,
        args={"task_id": "task-001"},
        queue=queue,
    )

    created_command, data = factories.TaskRunFactory().create(context)

    assert created_command is command
    assert data == {
        "task_id": "task-001",
    }

    skill_repository_constructor.assert_called_once_with(root=root)
    task_repository_constructor.assert_called_once_with(root=root)
    constitution_repository_constructor.assert_called_once_with(root=root)
    task_parser_constructor.assert_called_once_with()

    assert async_openai_constructor.call_count == 4
    assert async_openai_constructor.call_args_list == [
        call(
            base_url="https://researcher.example.com/v1",
            api_key="researcher-key",
        ),
        call(
            base_url="https://implementer.example.com/v1",
            api_key="implementer-key",
        ),
        call(
            base_url="https://tester.example.com/v1",
            api_key="tester-key",
        ),
        call(
            base_url="https://fixer.example.com/v1",
            api_key="fixer-key",
        ),
    ]

    assert llm_client_constructor.call_count == 4

    expected_models = [
        "researcher-model",
        "implementer-model",
        "tester-model",
        "fixer-model",
    ]

    expected_temperatures = [0.1, 0.2, 0.3, 0.4]

    for index, (client, model, temperature) in enumerate(
        zip(
            clients,
            expected_models,
            expected_temperatures,
            strict=True,
        ),
    ):
        assert llm_client_constructor.call_args_list[index].kwargs == {
            "client": client.chat.completions,
            "model": model,
            "opts": {"temperature": temperature},
        }

    assert agent_constructor.call_count == 4

    expected_iterations = [5, 6, 7, 8]

    for index, _ in enumerate(agents):
        agent_kwargs = agent_constructor.call_args_list[index].kwargs

        assert agent_kwargs["queue"] is queue
        assert agent_kwargs["skill_repository"] is skill_repository
        assert agent_kwargs["num_iterations"] == expected_iterations[index]
        assert isinstance(
            agent_kwargs["prompt_provider"],
            factories.PromptProvider,
        )
        assert len(agent_kwargs["response_parsers"]) == 1
        assert isinstance(
            agent_kwargs["response_parsers"][0],
            factories.OpenAIResponseParser,
        )

    researcher_kwargs = agent_constructor.call_args_list[0].kwargs

    assert len(researcher_kwargs["tools"]) == 2
    assert isinstance(researcher_kwargs["tools"][0], factories.ReadTool)
    assert isinstance(researcher_kwargs["tools"][1], factories.BashTool)

    assert len(researcher_kwargs["guardrails"]) == 2
    assert isinstance(
        researcher_kwargs["guardrails"][0],
        factories.WorkspaceGuardrail,
    )
    assert isinstance(
        researcher_kwargs["guardrails"][1],
        factories.BashGuardrail,
    )

    implementer_kwargs = agent_constructor.call_args_list[1].kwargs

    assert len(implementer_kwargs["tools"]) == 4
    assert isinstance(implementer_kwargs["tools"][0], factories.ReadTool)
    assert isinstance(implementer_kwargs["tools"][1], factories.AppendTool)
    assert isinstance(implementer_kwargs["tools"][2], factories.PatchTool)
    assert isinstance(implementer_kwargs["tools"][3], factories.LoadSkillTool)

    assert len(implementer_kwargs["guardrails"]) == 3
    assert isinstance(
        implementer_kwargs["guardrails"][0],
        factories.WorkspaceGuardrail,
    )
    assert isinstance(
        implementer_kwargs["guardrails"][1],
        factories.WorkspaceGuardrail,
    )
    assert isinstance(
        implementer_kwargs["guardrails"][2],
        factories.WorkspaceGuardrail,
    )

    tester_kwargs = agent_constructor.call_args_list[2].kwargs

    assert len(tester_kwargs["tools"]) == 4
    assert isinstance(tester_kwargs["tools"][0], factories.AppendTool)
    assert isinstance(tester_kwargs["tools"][1], factories.LoadSkillTool)
    assert isinstance(tester_kwargs["tools"][2], factories.BashTool)
    assert isinstance(tester_kwargs["tools"][3], factories.ReadTool)

    assert len(tester_kwargs["guardrails"]) == 3
    assert isinstance(
        tester_kwargs["guardrails"][0],
        factories.WorkspaceGuardrail,
    )
    assert isinstance(
        tester_kwargs["guardrails"][1],
        factories.WorkspaceGuardrail,
    )
    assert isinstance(
        tester_kwargs["guardrails"][2],
        factories.BashGuardrail,
    )

    fixer_kwargs = agent_constructor.call_args_list[3].kwargs

    assert len(fixer_kwargs["tools"]) == 4
    assert isinstance(fixer_kwargs["tools"][0], factories.BashTool)
    assert isinstance(fixer_kwargs["tools"][1], factories.ReadTool)
    assert isinstance(fixer_kwargs["tools"][2], factories.PatchTool)
    assert isinstance(fixer_kwargs["tools"][3], factories.LoadSkillTool)

    assert len(fixer_kwargs["guardrails"]) == 3
    assert isinstance(
        fixer_kwargs["guardrails"][0],
        factories.WorkspaceGuardrail,
    )
    assert isinstance(
        fixer_kwargs["guardrails"][1],
        factories.WorkspaceGuardrail,
    )
    assert isinstance(
        fixer_kwargs["guardrails"][2],
        factories.BashGuardrail,
    )

    command_constructor.assert_called_once_with(
        task_repository=task_repository,
        constitution_repository=constitution_repository,
        task_parser=task_parser,
        researcher_agent=researcher_agent,
        implementer_agent=implementer_agent,
        tester_agent=tester_agent,
        fixer_agent=fixer_agent,
    )


def test_task_run_factory_passes_dependencies_to_command(
    monkeypatch: pytest.MonkeyPatch,
    root: Path,
    queue: asyncio.Queue,
) -> None:
    config = {
        "agents": {
            name: {
                "provider": {
                    "base_url": f"https://{name}.example.com/v1",
                    "api_key": f"{name}-key",
                    "model": f"{name}-model",
                },
                "tools": [],
                "max_iterations": 1,
            }
            for name in (
                "researcher",
                "implementer",
                "tester",
                "fixer",
            )
        },
    }

    (root / "AGENT.yaml").write_text(
        factories.yaml.safe_dump(config),
        encoding="utf-8",
    )

    agents = [Mock() for _ in range(4)]
    agent_constructor = Mock(side_effect=agents)

    task_repository = Mock()
    constitution_repository = Mock()
    task_parser = Mock()
    command = object()
    command_constructor = Mock(return_value=command)

    monkeypatch.setattr(
        factories,
        "AsyncOpenAI",
        Mock(),
    )
    monkeypatch.setattr(
        factories,
        "LLMClient",
        Mock(),
    )
    monkeypatch.setattr(
        factories,
        "SkillRepository",
        Mock(),
    )
    monkeypatch.setattr(
        factories,
        "Agent",
        agent_constructor,
    )
    monkeypatch.setattr(
        factories,
        "TaskRepository",
        Mock(return_value=task_repository),
    )
    monkeypatch.setattr(
        factories,
        "ConstitutionRepository",
        Mock(return_value=constitution_repository),
    )
    monkeypatch.setattr(
        factories,
        "TaskParser",
        Mock(return_value=task_parser),
    )
    monkeypatch.setattr(
        factories,
        "TaskRunCommand",
        command_constructor,
    )

    context = TestContext(
        root=root,
        args={"task_id": "task-002"},
        queue=queue,
    )

    created_command, data = factories.TaskRunFactory().create(context)

    assert created_command is command
    assert data == {
        "task_id": "task-002",
    }

    command_constructor.assert_called_once_with(
        task_repository=task_repository,
        constitution_repository=constitution_repository,
        task_parser=task_parser,
        researcher_agent=agents[0],
        implementer_agent=agents[1],
        tester_agent=agents[2],
        fixer_agent=agents[3],
    )
