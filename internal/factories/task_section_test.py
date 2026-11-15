from pathlib import Path
from unittest.mock import call, patch

import pytest
import yaml

from internal.commands import CreateTaskSectionCommand
from internal.factories.task_section import TaskSectionFactory
from internal.prompts import (
    TASK_FINAL,
    TASK_GHERKIN_FINAL,
    TASK_GHERKIN_SYSTEM,
    TASK_GHERKIN_USER_TEMPLATE,
    TASK_PARTICIPANT_FINAL,
    TASK_PARTICIPANT_SYSTEM,
    TASK_PARTICIPANT_USER_TEMPLATE,
    TASK_SEQUENCE_FINAL,
    TASK_SEQUENCE_SYSTEM,
    TASK_SEQUENCE_USER_TEMPLATE,
    TASK_SYSTEM,
    TASK_USER_TEMPLATE,
)


@pytest.fixture
def config():
    return {
        "agents": {
            "task_builder": {
                "provider": {
                    "base_url": "http://localhost:8080/v1",
                    "api_key": "test-api-key",
                    "model": "test-model",
                    "temperature": 0.6,
                    "top_p": 0.95,
                    "presence_penalty": 0.0,
                },
            }
        }
    }


@pytest.fixture
def config_path(tmp_path, config):
    path = tmp_path / "AGENT.yaml"
    path.write_text(
        yaml.safe_dump(config),
        encoding="utf-8",
    )
    return path


def test_create_command_loads_config_and_creates_command(
    tmp_path,
    config_path,
):
    with (
        patch("internal.factories.task_section.OpenAI") as openai_class,
        patch("internal.factories.task_section.LLMClient") as llm_class,
        patch(
            "internal.factories.task_section.OpenAIResponseParser",
        ) as openai_parser_class,
        patch(
            "internal.factories.task_section.QwenResponseParser",
        ) as qwen_parser_class,
        patch(
            "internal.factories.task_section.TaskSectionPromptProvider",
        ) as prompt_provider_class,
        patch(
            "internal.factories.task_section.TaskSectionCreatorAgent",
        ) as agent_class,
        patch(
            "internal.factories.task_section.TaskSectionRepository",
        ) as repository_class,
    ):
        factory = TaskSectionFactory()

        result = factory.create_command({"root": str(tmp_path)})

    openai_class.assert_called_once_with(
        base_url="http://localhost:8080/v1",
        api_key="test-api-key",
    )

    llm_class.assert_called_once_with(
        client=openai_class.return_value,
        model="test-model",
        opts={
            "temperature": 0.6,
            "top_p": 0.95,
            "presence_penalty": 0.0,
        },
        response_parsers=[
            openai_parser_class.return_value,
            qwen_parser_class.return_value,
        ],
    )

    openai_parser_class.assert_called_once_with()
    qwen_parser_class.assert_called_once_with()

    assert prompt_provider_class.call_args_list == [
        call(
            system_template=TASK_SYSTEM,
            user_template=TASK_USER_TEMPLATE,
            final_prompt=TASK_FINAL,
        ),
        call(
            system_template=TASK_PARTICIPANT_SYSTEM,
            user_template=TASK_PARTICIPANT_USER_TEMPLATE,
            final_prompt=TASK_PARTICIPANT_FINAL,
        ),
        call(
            system_template=TASK_SEQUENCE_SYSTEM,
            user_template=TASK_SEQUENCE_USER_TEMPLATE,
            final_prompt=TASK_SEQUENCE_FINAL,
        ),
        call(
            system_template=TASK_GHERKIN_SYSTEM,
            user_template=TASK_GHERKIN_USER_TEMPLATE,
            final_prompt=TASK_GHERKIN_FINAL,
        ),
    ]

    agent_class.assert_called_once_with(
        llm=llm_class.return_value,
        task_prompt_provider=prompt_provider_class.return_value,
        participant_prompt_provider=prompt_provider_class.return_value,
        sequence_prompt_provider=prompt_provider_class.return_value,
        gherkin_prompt_provider=prompt_provider_class.return_value,
    )

    repository_class.assert_called_once_with(
        root=Path(tmp_path),
    )

    assert isinstance(result, CreateTaskSectionCommand)


def test_create_command_passes_agent_and_repository_to_command(
    tmp_path,
    config_path,
):
    with (
        patch("internal.factories.task_section.OpenAI"),
        patch("internal.factories.task_section.LLMClient"),
        patch("internal.factories.task_section.OpenAIResponseParser"),
        patch("internal.factories.task_section.QwenResponseParser"),
        patch("internal.factories.task_section.TaskSectionPromptProvider"),
        patch(
            "internal.factories.task_section.TaskSectionCreatorAgent",
        ) as agent_class,
        patch(
            "internal.factories.task_section.TaskSectionRepository",
        ) as repository_class,
        patch(
            "internal.factories.task_section.CreateTaskSectionCommand",
        ) as command_class,
    ):
        factory = TaskSectionFactory()

        result = factory.create_command({"root": str(tmp_path)})

    command_class.assert_called_once_with(
        task_section_agent=agent_class.return_value,
        task_section_repository=repository_class.return_value,
    )

    assert result is command_class.return_value


def test_create_command_reads_config_from_project_root(
    tmp_path,
    config_path,
):
    with (
        patch("internal.factories.task_section.OpenAI"),
        patch("internal.factories.task_section.LLMClient"),
        patch("internal.factories.task_section.OpenAIResponseParser"),
        patch("internal.factories.task_section.QwenResponseParser"),
        patch("internal.factories.task_section.TaskSectionPromptProvider"),
        patch("internal.factories.task_section.TaskSectionCreatorAgent"),
        patch("internal.factories.task_section.TaskSectionRepository"),
        patch("internal.factories.task_section.CreateTaskSectionCommand"),
    ):
        factory = TaskSectionFactory()

        factory.create_command({"root": str(tmp_path)})

    assert config_path.exists()


def test_create_command_raises_file_not_found_error_when_config_is_missing(
    tmp_path,
):
    factory = TaskSectionFactory()

    with (
        patch("internal.factories.task_section.OpenAI") as openai_class,
        pytest.raises(FileNotFoundError),
    ):
        factory.create_command({"root": str(tmp_path)})

    openai_class.assert_not_called()


def test_create_command_input_returns_all_arguments():
    factory = TaskSectionFactory()

    data = {
        "args": {
            "task_id": "001_create_user",
            "action": "DESCRIBE",
            "section": "participants",
            "item_id": 2,
            "comment": "Update the participant",
            "content": "Create a user",
        }
    }

    result = factory.create_command_input(data)

    assert result == {
        "task_id": "001_create_user",
        "action": "DESCRIBE",
        "section": "participants",
        "item_id": 2,
        "comment": "Update the participant",
        "content": "Create a user",
    }


def test_create_command_input_does_not_modify_input_data():
    factory = TaskSectionFactory()

    data = {
        "args": {
            "task_id": "001_create_user",
            "action": "START",
            "section": "task",
            "item_id": 0,
            "comment": "",
            "content": "",
        }
    }
    original_data = {
        "args": data["args"].copy(),
    }

    factory.create_command_input(data)

    assert data == original_data


@pytest.mark.parametrize(
    "missing_field",
    [
        "task_id",
        "action",
        "section",
        "item_id",
        "comment",
        "content",
    ],
)
def test_create_command_input_raises_key_error_when_required_field_is_missing(
    missing_field,
):
    factory = TaskSectionFactory()

    args = {
        "task_id": "001_create_user",
        "action": "START",
        "section": "task",
        "item_id": 0,
        "comment": "",
        "content": "",
    }
    del args[missing_field]

    with pytest.raises(KeyError):
        factory.create_command_input({"args": args})
