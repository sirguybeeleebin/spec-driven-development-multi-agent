from typing import Protocol

from internal.models import Role


class LLMClient(Protocol):
    def complete(
        self,
        messages: list[dict],
        tools: list[dict] | None = None,
    ) -> tuple[dict, dict]: ...


class PromptProvider(Protocol):
    @property
    def system(self) -> str: ...

    @property
    def final_user(self) -> str: ...

    def format_user(
        self,
        *,
        task_id: str,
        section: str,
        comment: str,
        content: str,
    ) -> str: ...

    def parse_final_response(self, response: str) -> dict: ...


class TaskSectionCreatorAgent:
    def __init__(
        self,
        *,
        llm: LLMClient,
        task_prompt_provider: PromptProvider,
        participant_prompt_provider: PromptProvider,
        sequence_prompt_provider: PromptProvider,
        gherkin_prompt_provider: PromptProvider,
    ) -> None:
        self._llm = llm
        self._prompt_providers = {
            "task": task_prompt_provider,
            "participants": participant_prompt_provider,
            "sequence": sequence_prompt_provider,
            "gherkins": gherkin_prompt_provider,
        }

    def run(
        self,
        *,
        task_id: str,
        section: str,
        comment: str,
        content: str,
        history: list[dict],
    ) -> dict:
        prompt_provider = self._prompt_providers[section]

        messages = [
            {
                "role": Role.SYSTEM,
                "content": prompt_provider.system,
            },
            *history,
            {
                "role": Role.USER,
                "content": prompt_provider.format_user(
                    task_id=task_id,
                    section=section,
                    comment=comment,
                    content=content,
                ),
            },
        ]

        metrics = []

        response, iteration_metrics = self._llm.complete(
            messages=messages,
        )
        messages.append(response)
        metrics.append(iteration_metrics)

        messages.append(
            {
                "role": Role.USER,
                "content": prompt_provider.final_user,
            }
        )

        response, final_metrics = self._llm.complete(
            messages=messages,
        )
        messages.append(response)
        metrics.append(final_metrics)

        final = prompt_provider.parse_final_response(
            response["content"],
        )

        return {
            "final": final,
            "messages": messages,
            "metrics": metrics,
        }
