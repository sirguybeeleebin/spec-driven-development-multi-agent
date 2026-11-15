from pathlib import Path

import yaml
from openai import OpenAI

from internal.agents import TaskSectionCreatorAgent
from internal.commands import CreateTaskSectionCommand
from internal.llm import LLMClient
from internal.llm.responseparsers import OpenAIResponseParser, QwenResponseParser
from internal.promptproviders import TaskSectionPromptProvider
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
from internal.repositories import TaskSectionRepository


class TaskSectionFactory:
    def create_command(self, data: dict) -> CreateTaskSectionCommand:
        root = Path(data["root"])

        config = yaml.safe_load((root / "AGENT.yaml").read_text(encoding="utf-8"))
        provider_config = config["agents"]["task_builder"]["provider"]

        openai_client = OpenAI(
            base_url=provider_config["base_url"],
            api_key=provider_config["api_key"],
        )

        llm = LLMClient(
            client=openai_client,
            model=provider_config["model"],
            opts={key: value for key, value in provider_config.items() if key not in {"base_url", "api_key", "model"}},
            response_parsers=[
                OpenAIResponseParser(),
                QwenResponseParser(),
            ],
        )

        agent = TaskSectionCreatorAgent(
            llm=llm,
            task_prompt_provider=TaskSectionPromptProvider(
                system_template=TASK_SYSTEM,
                user_template=TASK_USER_TEMPLATE,
                final_prompt=TASK_FINAL,
            ),
            participant_prompt_provider=TaskSectionPromptProvider(
                system_template=TASK_PARTICIPANT_SYSTEM,
                user_template=TASK_PARTICIPANT_USER_TEMPLATE,
                final_prompt=TASK_PARTICIPANT_FINAL,
            ),
            sequence_prompt_provider=TaskSectionPromptProvider(
                system_template=TASK_SEQUENCE_SYSTEM,
                user_template=TASK_SEQUENCE_USER_TEMPLATE,
                final_prompt=TASK_SEQUENCE_FINAL,
            ),
            gherkin_prompt_provider=TaskSectionPromptProvider(
                system_template=TASK_GHERKIN_SYSTEM,
                user_template=TASK_GHERKIN_USER_TEMPLATE,
                final_prompt=TASK_GHERKIN_FINAL,
            ),
        )

        repository = TaskSectionRepository(root=root)

        return CreateTaskSectionCommand(
            task_section_agent=agent,
            task_section_repository=repository,
        )

    def create_command_input(self, data: dict) -> dict:
        args = data["args"]

        return {
            "task_id": args["task_id"],
            "action": args["action"],
            "section": args["section"],
            "item_id": args["item_id"],
            "comment": args["comment"],
            "content": args["content"],
        }
