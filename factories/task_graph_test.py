from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import Mock

import factories.task_graph as pipeline_factory
from models import Tools


def make_context(root, args=None):
    ctx = Mock(spec=pipeline_factory.Context)
    ctx.root = root
    ctx.args = args if args is not None else {}
    ctx.queue = object()
    return ctx


def make_agent_config(tools, model="test-model"):
    return {
        "provider": {
            "base_url": "https://example.com/v1",
            "api_key": "test-api-key",
            "model": model,
            "temperature": 0.2,
            "max_tokens": 4096,
        },
        "tools": [tool.value for tool in tools],
        "max_iterations": 5,
    }


def make_agent_yaml():
    return {
        "agents": {
            "researcher": make_agent_config(
                [
                    Tools.READ,
                    Tools.APPEND,
                    Tools.BASH,
                    Tools.LOAD_SKILL,
                ],
                "researcher-model",
            ),
            "implementer": make_agent_config(
                [
                    Tools.READ,
                    Tools.PATCH,
                    Tools.BASH,
                ],
                "implementer-model",
            ),
            "tester": make_agent_config(
                [
                    Tools.READ,
                    Tools.BASH,
                ],
                "tester-model",
            ),
            "fixer": make_agent_config(
                [
                    Tools.READ,
                    Tools.PATCH,
                    Tools.BASH,
                ],
                "fixer-model",
            ),
        },
    }


def patch_dependencies(monkeypatch):
    agents = []

    def create_agent(**kwargs):
        agent = SimpleNamespace(**kwargs)
        agents.append(agent)
        return agent

    monkeypatch.setattr(
        pipeline_factory,
        "Agent",
        Mock(side_effect=create_agent),
    )

    openai_clients = []

    def create_openai_client(**kwargs):
        completion = object()
        openai_clients.append(kwargs)
        return SimpleNamespace(
            chat=SimpleNamespace(completions=completion),
        )

    monkeypatch.setattr(
        pipeline_factory,
        "AsyncOpenAI",
        Mock(side_effect=create_openai_client),
    )

    llm_clients = []

    def create_llm_client(**kwargs):
        client = SimpleNamespace(**kwargs)
        llm_clients.append(kwargs)
        return client

    monkeypatch.setattr(
        pipeline_factory,
        "LLMClient",
        Mock(side_effect=create_llm_client),
    )

    prompt_providers = []

    def create_prompt_provider(**kwargs):
        provider = SimpleNamespace(**kwargs)
        prompt_providers.append(kwargs)
        return provider

    monkeypatch.setattr(
        pipeline_factory,
        "PromptProvider",
        Mock(side_effect=create_prompt_provider),
    )

    tool_factories = {
        "ReadTool": "read-tool",
        "AppendTool": "append-tool",
        "PatchTool": "patch-tool",
        "BashTool": "bash-tool",
        "LoadSkillTool": "load-skill-tool",
    }

    for name, result in tool_factories.items():
        monkeypatch.setattr(
            pipeline_factory,
            name,
            Mock(return_value=result),
        )

    monkeypatch.setattr(
        pipeline_factory,
        "WorkspaceGuardrail",
        Mock(return_value="workspace-guardrail"),
    )
    monkeypatch.setattr(
        pipeline_factory,
        "BashGuardrail",
        Mock(return_value="bash-guardrail"),
    )

    monkeypatch.setattr(
        pipeline_factory,
        "SkillRepository",
        Mock(return_value="skill-repository"),
    )

    openai_parser = object()
    qwen_parser = object()

    monkeypatch.setattr(
        pipeline_factory,
        "OpenAIResponseParser",
        Mock(return_value=openai_parser),
    )
    monkeypatch.setattr(
        pipeline_factory,
        "QwenResponseParser",
        Mock(return_value=qwen_parser),
    )

    task_repository = object()
    graph_repository = object()
    constitution_repository = object()
    task_parser = object()
    graph_parser = object()
    command = object()

    monkeypatch.setattr(
        pipeline_factory,
        "TaskRepository",
        Mock(return_value=task_repository),
    )
    monkeypatch.setattr(
        pipeline_factory,
        "TaskGraphRepository",
        Mock(return_value=graph_repository),
    )
    monkeypatch.setattr(
        pipeline_factory,
        "ConstitutionRepository",
        Mock(return_value=constitution_repository),
    )
    monkeypatch.setattr(
        pipeline_factory,
        "TaskParser",
        Mock(return_value=task_parser),
    )
    monkeypatch.setattr(
        pipeline_factory,
        "GraphParser",
        Mock(return_value=graph_parser),
    )
    monkeypatch.setattr(
        pipeline_factory,
        "TaskGraphRunCommand",
        Mock(return_value=command),
    )

    return SimpleNamespace(
        agents=agents,
        openai_clients=openai_clients,
        llm_clients=llm_clients,
        prompt_providers=prompt_providers,
        openai_parser=openai_parser,
        qwen_parser=qwen_parser,
        task_repository=task_repository,
        graph_repository=graph_repository,
        constitution_repository=constitution_repository,
        task_parser=task_parser,
        graph_parser=graph_parser,
        command=command,
    )


def test_make_pipeline_run_command_builds_all_agents(
    tmp_path,
    monkeypatch,
):
    root = tmp_path
    config = make_agent_yaml()

    (root / "AGENT.yaml").write_text(
        pipeline_factory.yaml.safe_dump(config),
        encoding="utf-8",
    )

    args = {"graph_id": "graph-1"}
    ctx = make_context(root, args)

    dependencies = patch_dependencies(monkeypatch)

    result_command, result_args = pipeline_factory.make_pipeline_run_command(ctx)

    assert result_command is dependencies.command
    assert result_args is args
    assert len(dependencies.agents) == 4

    expected_prompts = [
        (
            pipeline_factory.RESEARCHER_SYSTEM,
            pipeline_factory.RESEARCHER_USER_TEMPLATE,
            pipeline_factory.RESEARCHER_FINAL,
        ),
        (
            pipeline_factory.IMPLEMENTER_SYSTEM,
            pipeline_factory.IMPLEMENTER_USER_TEMPLATE,
            pipeline_factory.IMPLEMENTER_FINAL,
        ),
        (
            pipeline_factory.TESTER_SYSTEM,
            pipeline_factory.TESTER_USER_TEMPLATE,
            pipeline_factory.TESTER_FINAL,
        ),
        (
            pipeline_factory.FIXER_SYSTEM,
            pipeline_factory.FIXER_USER_TEMPLATE,
            pipeline_factory.FIXER_FINAL,
        ),
    ]

    expected_models = [
        "researcher-model",
        "implementer-model",
        "tester-model",
        "fixer-model",
    ]

    for agent, prompts, model in zip(
        dependencies.agents,
        expected_prompts,
        expected_models,
        strict=True,
    ):
        assert agent.queue is ctx.queue
        assert agent.llm_client.model == model
        assert agent.llm_client.opts == {
            "temperature": 0.2,
            "max_tokens": 4096,
        }

        assert agent.prompt_provider.system == prompts[0]
        assert agent.prompt_provider.user_template == prompts[1]
        assert agent.prompt_provider.final == prompts[2]

        assert agent.skill_repository == "skill-repository"
        assert agent.response_parsers == [
            dependencies.openai_parser,
            dependencies.qwen_parser,
        ]
        assert agent.num_iterations == 5

    assert dependencies.agents[0].tools == [
        "read-tool",
        "append-tool",
        "bash-tool",
        "load-skill-tool",
    ]
    assert dependencies.agents[1].tools == [
        "read-tool",
        "patch-tool",
        "bash-tool",
    ]
    assert dependencies.agents[2].tools == [
        "read-tool",
        "bash-tool",
    ]
    assert dependencies.agents[3].tools == [
        "read-tool",
        "patch-tool",
        "bash-tool",
    ]

    assert dependencies.agents[0].guardrails == [
        "workspace-guardrail",
        "workspace-guardrail",
        "bash-guardrail",
    ]
    assert dependencies.agents[1].guardrails == [
        "workspace-guardrail",
        "workspace-guardrail",
        "bash-guardrail",
    ]
    assert dependencies.agents[2].guardrails == [
        "workspace-guardrail",
        "bash-guardrail",
    ]
    assert dependencies.agents[3].guardrails == [
        "workspace-guardrail",
        "workspace-guardrail",
        "bash-guardrail",
    ]

    assert len(dependencies.openai_clients) == 4
    assert len(dependencies.llm_clients) == 4
    assert len(dependencies.prompt_providers) == 4

    pipeline_factory.TaskRepository.assert_called_once_with(root=root)
    pipeline_factory.TaskGraphRepository.assert_called_once_with(root=root)
    pipeline_factory.ConstitutionRepository.assert_called_once_with(
        root=root,
    )
    pipeline_factory.TaskParser.assert_called_once_with()
    pipeline_factory.GraphParser.assert_called_once_with()

    pipeline_factory.TaskGraphRunCommand.assert_called_once_with(
        task_repository=dependencies.task_repository,
        workflow_repository=dependencies.graph_repository,
        constitution_repository=dependencies.constitution_repository,
        task_parser=dependencies.task_parser,
        graph_parser=dependencies.graph_parser,
        researcher_agent=dependencies.agents[0],
        implementer_agent=dependencies.agents[1],
        tester_agent=dependencies.agents[2],
        fixer_agent=dependencies.agents[3],
    )


def test_make_pipeline_run_command_uses_configured_provider_options(
    tmp_path,
    monkeypatch,
):
    root = tmp_path
    config = make_agent_yaml()

    config["agents"]["researcher"]["provider"].update(
        {
            "base_url": "https://researcher.example.com/v1",
            "api_key": "researcher-key",
            "model": "custom-researcher-model",
            "temperature": 0.7,
            "top_p": 0.9,
        },
    )

    (root / "AGENT.yaml").write_text(
        pipeline_factory.yaml.safe_dump(config),
        encoding="utf-8",
    )

    ctx = make_context(root)
    dependencies = patch_dependencies(monkeypatch)

    pipeline_factory.make_pipeline_run_command(ctx)

    assert dependencies.openai_clients[0] == {
        "base_url": "https://researcher.example.com/v1",
        "api_key": "researcher-key",
    }

    researcher_llm_config = dependencies.llm_clients[0]

    assert researcher_llm_config["model"] == "custom-researcher-model"
    assert researcher_llm_config["opts"] == {
        "temperature": 0.7,
        "max_tokens": 4096,
        "top_p": 0.9,
    }


def test_make_pipeline_run_command_uses_individual_agent_configurations(
    tmp_path,
    monkeypatch,
):
    root = tmp_path
    config = make_agent_yaml()

    config["agents"]["implementer"]["provider"]["model"] = "custom-implementer-model"
    config["agents"]["implementer"]["provider"]["temperature"] = 0.5
    config["agents"]["implementer"]["max_iterations"] = 10

    config["agents"]["tester"]["provider"]["model"] = "custom-tester-model"
    config["agents"]["tester"]["provider"]["temperature"] = 0.1
    config["agents"]["tester"]["max_iterations"] = 3

    config["agents"]["fixer"]["provider"]["model"] = "custom-fixer-model"
    config["agents"]["fixer"]["provider"]["top_p"] = 0.8
    config["agents"]["fixer"]["max_iterations"] = 7

    (root / "AGENT.yaml").write_text(
        pipeline_factory.yaml.safe_dump(config),
        encoding="utf-8",
    )

    ctx = make_context(root)
    dependencies = patch_dependencies(monkeypatch)

    pipeline_factory.make_pipeline_run_command(ctx)

    implementer = dependencies.agents[1]
    tester = dependencies.agents[2]
    fixer = dependencies.agents[3]

    assert implementer.llm_client.model == "custom-implementer-model"
    assert implementer.llm_client.opts == {
        "temperature": 0.5,
        "max_tokens": 4096,
    }
    assert implementer.num_iterations == 10

    assert tester.llm_client.model == "custom-tester-model"
    assert tester.llm_client.opts == {
        "temperature": 0.1,
        "max_tokens": 4096,
    }
    assert tester.num_iterations == 3

    assert fixer.llm_client.model == "custom-fixer-model"
    assert fixer.llm_client.opts == {
        "temperature": 0.2,
        "max_tokens": 4096,
        "top_p": 0.8,
    }
    assert fixer.num_iterations == 7
