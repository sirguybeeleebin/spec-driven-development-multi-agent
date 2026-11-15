from __future__ import annotations

import json
import re
from pathlib import Path


class FixerAgentPromptProvider:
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
        current_implementation_file: Path,
        current_implementation: str,
        current_test_file: Path,
        current_test: str,
        tester_agent_result: dict,
        skills: list[dict],
    ) -> str:
        none = "_(none)_"

        tester_agent_result_text = json.dumps(
            tester_agent_result,
            ensure_ascii=False,
            indent=2,
        )

        skills_text = (
            "\n\n".join(f"## Skill: {skill['name']}\n\n{skill['description']}" for skill in skills) if skills else none
        )

        return self._user.format(
            current_implementation_file=str(current_implementation_file),
            current_implementation=current_implementation or none,
            current_test_file=str(current_test_file),
            current_test=current_test or none,
            tester_agent_result=tester_agent_result_text,
            skills=skills_text,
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
