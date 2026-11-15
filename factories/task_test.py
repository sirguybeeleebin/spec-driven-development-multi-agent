from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import Mock

import factories.task as task_factory
from models import Tools


def make_context(root, args=None):
    ctx = Mock(spec=task_factory.Context)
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


def test_make_task_add_command(tmp_path, monkeypatch):
    root = tmp_path
    args = {"specification_id": "specification-1"}
    ctx = make_context(root, args)

    specification_repository = object()
    task_repository = object()
    composer = object()
    command = object()

    specification_repository_factory = Mock(
        return_value=specification_repository,
    )
    task_repository_factory = Mock(return_value=task_repository)
    composer_factory = Mock(return_value=composer)
    task_add_command_factory = Mock(return_value=command)

    monkeypatch.setattr(
        task_factory,
        "SpecificationRepository",
        specification_repository_factory,
    )
    monkeypatch.setattr(
        task_factory,
        "TaskRepository",
        task_repository_factory,
    )
    monkeypatch.setattr(
        task_factory,
        "Composer",
        composer_factory,
    )
    monkeypatch.setattr(
        task_factory,
        "TaskAddCommand",
        task_add_command_factory,
    )

    result_command, result_args = task_factory.make_task_add_command(ctx)

    assert result_command is command
    assert result_args is args

    specification_repository_factory.assert_called_once_with(root=root)
    task_repository_factory.assert_called_once_with(root=root)
    composer_factory.assert_called_once_with()

    task_add_command_factory.assert_called_once_with(
        specification_repository=specification_repository,
        task_repository=task_repository,
        specification_composer=composer,
    )


def test_make_task_run_command_builds_all_agents(tmp_path, monkeypatch):
    root = tmp_path
    config = make_agent_yaml()

    (root / "AGENT.yaml").write_text(
        task_factory.yaml.safe_dump(config),
        encoding="utf-8",
    )

    args = {"task_id": "task-1"}
    ctx = make_context(root, args)

    agents = []

    def create_agent(**kwargs):
        agent = SimpleNamespace(**kwargs)
        agents.append(agent)
        return agent

    agent_factory = Mock(side_effect=create_agent)
    monkeypatch.setattr(
        task_factory,
        "Agent",
        agent_factory,
    )

    completion = object()
    openai_client_factory = Mock(
        return_value=SimpleNamespace(
            chat=SimpleNamespace(completions=completion),
        ),
    )
    monkeypatch.setattr(
        task_factory,
        "AsyncOpenAI",
        openai_client_factory,
    )

    llm_client_factory = Mock(
        side_effect=lambda **kwargs: SimpleNamespace(**kwargs),
    )
    prompt_provider_factory = Mock(
        side_effect=lambda **kwargs: SimpleNamespace(**kwargs),
    )

    monkeypatch.setattr(
        task_factory,
        "LLMClient",
        llm_client_factory,
    )
    monkeypatch.setattr(
        task_factory,
        "PromptProvider",
        prompt_provider_factory,
    )

    read_tool_factory = Mock(return_value="read-tool")
    append_tool_factory = Mock(return_value="append-tool")
    patch_tool_factory = Mock(return_value="patch-tool")
    bash_tool_factory = Mock(return_value="bash-tool")
    load_skill_tool_factory = Mock(return_value="load-skill-tool")

    monkeypatch.setattr(task_factory, "ReadTool", read_tool_factory)
    monkeypatch.setattr(task_factory, "AppendTool", append_tool_factory)
    monkeypatch.setattr(task_factory, "PatchTool", patch_tool_factory)
    monkeypatch.setattr(task_factory, "BashTool", bash_tool_factory)
    monkeypatch.setattr(
        task_factory,
        "LoadSkillTool",
        load_skill_tool_factory,
    )

    workspace_guardrail_factory = Mock(
        return_value="workspace-guardrail",
    )
    bash_guardrail_factory = Mock(
        return_value="bash-guardrail",
    )

    monkeypatch.setattr(
        task_factory,
        "WorkspaceGuardrail",
        workspace_guardrail_factory,
    )
    monkeypatch.setattr(
        task_factory,
        "BashGuardrail",
        bash_guardrail_factory,
    )

    skill_repository_factory = Mock(
        return_value="skill-repository",
    )
    monkeypatch.setattr(
        task_factory,
        "SkillRepository",
        skill_repository_factory,
    )

    openai_parser = object()
    qwen_parser = object()

    openai_parser_factory = Mock(return_value=openai_parser)
    qwen_parser_factory = Mock(return_value=qwen_parser)

    monkeypatch.setattr(
        task_factory,
        "OpenAIResponseParser",
        openai_parser_factory,
    )
    monkeypatch.setattr(
        task_factory,
        "QwenResponseParser",
        qwen_parser_factory,
    )

    task_repository = object()
    constitution_repository = object()
    task_parser = object()
    command = object()

    task_repository_factory = Mock(return_value=task_repository)
    constitution_repository_factory = Mock(
        return_value=constitution_repository,
    )
    task_parser_factory = Mock(return_value=task_parser)
    task_run_command_factory = Mock(return_value=command)

    monkeypatch.setattr(
        task_factory,
        "TaskRepository",
        task_repository_factory,
    )
    monkeypatch.setattr(
        task_factory,
        "ConstitutionRepository",
        constitution_repository_factory,
    )
    monkeypatch.setattr(
        task_factory,
        "TaskParser",
        task_parser_factory,
    )
    monkeypatch.setattr(
        task_factory,
        "TaskRunCommand",
        task_run_command_factory,
    )

    result_command, result_args = task_factory.make_task_run_command(ctx)

    assert result_command is command
    assert result_args is args
    assert len(agents) == 4

    expected_prompts = [
        (
            task_factory.RESEARCHER_SYSTEM,
            task_factory.RESEARCHER_USER_TEMPLATE,
            task_factory.RESEARCHER_FINAL,
        ),
        (
            task_factory.IMPLEMENTER_SYSTEM,
            task_factory.IMPLEMENTER_USER_TEMPLATE,
            task_factory.IMPLEMENTER_FINAL,
        ),
        (
            task_factory.TESTER_SYSTEM,
            task_factory.TESTER_USER_TEMPLATE,
            task_factory.TESTER_FINAL,
        ),
        (
            task_factory.FIXER_SYSTEM,
            task_factory.FIXER_USER_TEMPLATE,
            task_factory.FIXER_FINAL,
        ),
    ]

    expected_models = [
        "researcher-model",
        "implementer-model",
        "tester-model",
        "fixer-model",
    ]

    for agent, prompts, model in zip(
        agents,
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
            openai_parser,
            qwen_parser,
        ]
        assert agent.num_iterations == 5

    assert agents[0].tools == [
        "read-tool",
        "append-tool",
        "bash-tool",
        "load-skill-tool",
    ]
    assert agents[1].tools == [
        "read-tool",
        "patch-tool",
        "bash-tool",
    ]
    assert agents[2].tools == [
        "read-tool",
        "bash-tool",
    ]
    assert agents[3].tools == [
        "read-tool",
        "patch-tool",
        "bash-tool",
    ]

    assert agents[0].guardrails == [
        "workspace-guardrail",
        "workspace-guardrail",
        "bash-guardrail",
    ]
    assert agents[1].guardrails == [
        "workspace-guardrail",
        "workspace-guardrail",
        "bash-guardrail",
    ]
    assert agents[2].guardrails == [
        "workspace-guardrail",
        "bash-guardrail",
    ]
    assert agents[3].guardrails == [
        "workspace-guardrail",
        "workspace-guardrail",
        "bash-guardrail",
    ]

    assert openai_client_factory.call_count == 4
    assert llm_client_factory.call_count == 4
    assert prompt_provider_factory.call_count == 4

    task_repository_factory.assert_called_once_with(root=root)
    constitution_repository_factory.assert_called_once_with(root=root)
    task_parser_factory.assert_called_once_with()

    task_run_command_factory.assert_called_once_with(
        task_repository=task_repository,
        constitution_repository=constitution_repository,
        task_parser=task_parser,
        researcher_agent=agents[0],
        implementer_agent=agents[1],
        tester_agent=agents[2],
        fixer_agent=agents[3],
    )


def test_make_task_run_command_uses_configured_provider_options(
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
        task_factory.yaml.safe_dump(config),
        encoding="utf-8",
    )

    ctx = make_context(root)

    agents = []

    def create_agent(**kwargs):
        agents.append(kwargs)
        return object()

    monkeypatch.setattr(
        task_factory,
        "Agent",
        Mock(side_effect=create_agent),
    )

    openai_clients = []

    def create_openai_client(**kwargs):
        openai_clients.append(kwargs)
        return SimpleNamespace(
            chat=SimpleNamespace(completions=object()),
        )

    monkeypatch.setattr(
        task_factory,
        "AsyncOpenAI",
        Mock(side_effect=create_openai_client),
    )

    llm_client_factory = Mock(return_value=object())
    monkeypatch.setattr(
        task_factory,
        "LLMClient",
        llm_client_factory,
    )
    monkeypatch.setattr(
        task_factory,
        "PromptProvider",
        Mock(return_value=object()),
    )

    for name in (
        "ReadTool",
        "AppendTool",
        "PatchTool",
        "BashTool",
        "LoadSkillTool",
        "WorkspaceGuardrail",
        "BashGuardrail",
        "SkillRepository",
        "OpenAIResponseParser",
        "QwenResponseParser",
        "TaskRepository",
        "ConstitutionRepository",
        "TaskParser",
        "TaskRunCommand",
    ):
        monkeypatch.setattr(
            task_factory,
            name,
            Mock(return_value=object()),
        )

    task_factory.make_task_run_command(ctx)

    assert openai_clients[0] == {
        "base_url": "https://researcher.example.com/v1",
        "api_key": "researcher-key",
    }

    researcher_llm_call = llm_client_factory.call_args_list[0]

    assert researcher_llm_call.kwargs["model"] == "custom-researcher-model"
    assert researcher_llm_call.kwargs["opts"] == {
        "temperature": 0.7,
        "max_tokens": 4096,
        "top_p": 0.9,
    }
