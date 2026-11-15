from __future__ import annotations

import json


class ImplementerAgentPromptProvider:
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

        def format_interface(interface: dict | None) -> str:
            if not interface:
                return none

            language = value_or_none(interface.get("language"))
            code = value_or_none(interface.get("code"))

            return "\n".join(
                [
                    f"Language: {language}",
                    "",
                    code,
                ],
            )

        current_interface_text = format_interface(
            context.get("current_interface"),
        )

        related_interfaces = context.get("related_interfaces") or []

        related_interfaces_text = (
            "\n\n".join(
                "\n".join(
                    [
                        f"### Related Interface {index}",
                        "",
                        format_interface(interface),
                    ],
                )
                for index, interface in enumerate(
                    related_interfaces,
                    start=1,
                )
            )
            if related_interfaces
            else none
        )

        sequence = context.get("sequence") or {}

        sequence_text = (
            "\n".join(
                [
                    f"Language: {value_or_none(sequence.get('language'))}",
                    "",
                    value_or_none(sequence.get("code")),
                ],
            )
            if sequence
            else none
        )

        skills_text = (
            "\n\n".join(
                "\n".join(
                    [
                        f"### {value_or_none(skill.get('name'))}",
                        "",
                        value_or_none(skill.get("description")),
                    ],
                )
                for skill in skills
            )
            if skills
            else none
        )

        return self._user.format(
            goal=value_or_none(context.get("goal")),
            current_fqn=value_or_none(context.get("current_fqn")),
            current_interface=current_interface_text,
            related_interfaces=related_interfaces_text,
            sequence=sequence_text,
            constitution=value_or_none(context.get("constitution")),
            researcher_agent_results=json.dumps(
                context.get("researcher_agent_results"),
                ensure_ascii=False,
                indent=2,
            ),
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

        raise ValueError(
            "JSON object not found in final response",
        )
