from __future__ import annotations

import json
import re


class ResearcherAgentPromptProvider:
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

        task_text = "\n".join(
            [
                f"ID: {value_or_none(context.get('task_id'))}",
                f"Goal: {value_or_none(context.get('goal'))}",
            ]
        )

        participants = context.get("participants") or []

        participants_text = (
            "\n\n".join(
                "\n".join(
                    [
                        f"### `{value_or_none(participant.get('fqn'))}`",
                        f"Type: `{value_or_none(participant.get('type'))}`",
                        f"Description: {value_or_none(participant.get('description'))}",
                        "Steps:",
                        ("\n".join(f"- {value_or_none(step)}" for step in participant.get("steps") or []) or none),
                        f"Returns: {value_or_none(participant.get('returns'))}",
                    ]
                )
                for participant in participants
            )
            if participants
            else none
        )

        participant_interfaces_text = (
            "\n\n".join(
                "\n".join(
                    [
                        f"### `{value_or_none(participant.get('fqn'))}`",
                        (f"Language: {value_or_none((participant.get('interface') or {}).get('language'))}"),
                        value_or_none((participant.get("interface") or {}).get("code")),
                    ]
                )
                for participant in participants
            )
            if participants
            else none
        )

        sequence = context.get("sequence") or {}

        sequence_text = (
            "\n".join(
                [
                    f"Language: {value_or_none(sequence.get('language'))}",
                    value_or_none(sequence.get("code")),
                ]
            )
            if sequence
            else none
        )

        skills_text = (
            "\n\n".join(
                "\n".join(
                    [
                        f"### {value_or_none(skill.get('name'))}",
                        value_or_none(skill.get("description")),
                    ]
                )
                for skill in skills
            )
            if skills
            else none
        )

        return self._user.format(
            task=task_text,
            participants=participants_text,
            participant_interfaces=participant_interfaces_text,
            sequence=sequence_text,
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
                raise ValueError(
                    "JSON object not found in final response",
                ) from error

            return json.loads(match.group(1) or match.group(2))
