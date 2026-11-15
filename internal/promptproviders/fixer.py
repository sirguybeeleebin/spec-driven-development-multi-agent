from __future__ import annotations

import json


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
        context: dict,
        skills: list[dict],
    ) -> str:
        none = "_(none)_"

        def value_or_none(value: object) -> str:
            if value is None or value == "":
                return none
            return str(value)

        tester_agent_result = context["tester_agent_result"]

        tester_agent_result_text = (
            tester_agent_result
            if isinstance(tester_agent_result, str)
            else json.dumps(
                tester_agent_result,
                ensure_ascii=False,
                indent=2,
            )
        )

        skills_text = (
            "\n\n".join(f"## Skill: {skill['name']}\n\n{skill['description']}" for skill in skills) if skills else none
        )

        return self._user.format(
            current_implementation_file=value_or_none(
                context.get("current_implementation_file"),
            ),
            current_implementation=value_or_none(
                context.get("current_implementation"),
            ),
            current_test_file=value_or_none(
                context.get("current_test_file"),
            ),
            current_test=value_or_none(
                context.get("current_test"),
            ),
            tester_agent_result=tester_agent_result_text,
            skills=skills_text,
        )

    def parse_final_response(self, response: str) -> dict:
        decoder = json.JSONDecoder()

        try:
            result = decoder.decode(response.strip())
        except json.JSONDecodeError:
            result = None

        if isinstance(result, dict):
            return result

        for index, character in enumerate(response):
            if character != "{":
                continue

            try:
                result, _ = decoder.raw_decode(response, index)
            except json.JSONDecodeError:
                continue

            if isinstance(result, dict):
                return result

        raise ValueError("JSON object not found in final response")
