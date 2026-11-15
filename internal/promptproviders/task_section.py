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
        task_id: str,
        section: str,
        comment: str,
        content: str,
    ) -> str:
        return self._user.format(
            task_id=task_id,
            section=section,
            comment=comment or "_(none)_",
            content=content or "_(none)_",
        )

    def parse_final_response(self, response: str) -> dict:
        try:
            return json.loads(response)
        except json.JSONDecodeError as error:
            match = re.search(
                r"```(?:json)?\s*(\{.*?\})\s*```|(\{.*\})",
                response,
                re.DOTALL,
            )

            if not match:
                raise ValueError("JSON object not found in final response") from error

            return json.loads(match.group(1) or match.group(2))
