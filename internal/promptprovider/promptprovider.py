from __future__ import annotations

import json

from jinja2 import Template


class PromptProvider:
    def __init__(
        self,
        *,
        system: Template,
        user_template: Template,
        final: Template,
    ) -> None:
        self._system = system
        self._user_template = user_template
        self._final = final

    @property
    def system(self) -> str:
        return self._system.render()

    @property
    def final_user(self) -> str:
        return self._final.render()

    def format_user(
        self,
        context: dict,
        skills: list[dict],
    ) -> str:
        return self._user_template.render(
            **context,
            skills=skills,
        )

    def parse_final_response(self, response: str) -> dict:
        response = response.strip()

        if response.startswith("```"):
            response = response.removeprefix("```json").removeprefix("```")
            response = response.removesuffix("```").strip()

        result = json.loads(response)

        if not isinstance(result, dict):
            raise ValueError("Agent response must be a JSON object")

        return result
