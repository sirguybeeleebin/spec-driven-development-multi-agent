from __future__ import annotations

import json
import re


class TaskSectionPromptProvider:
    def __init__(
        self,
        *,
        system_template: str,
        user_template: str,
        final_prompt: str,
    ) -> None:
        self._system = system_template
        self._user = user_template
        self._final = final_prompt

    @property
    def system(self) -> str:
        return self._system

    @property
    def final_user(self) -> str:
        return self._final

    def format_user(
        self,
        *,
        context: dict,
        skills: list[dict],
    ) -> str:
        none = "_(none)_"

        skills_text = (
            "\n\n".join(f"### {skill['name']}\n\n{skill['description']}" for skill in skills) if skills else none
        )

        return self._user.format(
            task_id=context["task_id"],
            comment=context["comment"] or none,
            content=context["content"] or none,
            skills=skills_text,
        )

    def parse_final_response(self, response: str) -> dict:
        try:
            result = json.loads(response)
        except json.JSONDecodeError as error:
            match = re.search(
                r"```(?:json)?\s*(\{.*?\})\s*```|(\{.*\})",
                response,
                re.DOTALL,
            )

            if match is None:
                raise ValueError("JSON object not found in final response") from error

            result = json.loads(match.group(1) or match.group(2))

        if not isinstance(result, dict):
            raise ValueError("Final response must be a JSON object")

        return result
