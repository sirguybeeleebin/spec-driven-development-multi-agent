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
        root: str,
        tree: str,
        task_id: str,
        goal: str,
        participants: list[dict],
        sequence: dict,
        skills: list[dict],
    ) -> str:
        none = "_(none)_"

        task_text = f"ID: {task_id}\nGoal: {goal}"

        participants_text = (
            "\n\n".join(
                "\n".join(
                    [
                        f"### `{participant['fqn']}`",
                        f"Type: `{participant['type']}`",
                        f"Description: {participant['description']}",
                        "Steps:",
                        ("\n".join(f"- {step}" for step in participant["steps"]) if participant["steps"] else none),
                        f"Returns: {participant.get('returns') or none}",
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
                        f"### `{participant['fqn']}`",
                        f"Language: {participant['interface']['language']}",
                        participant["interface"]["code"],
                    ]
                )
                for participant in participants
            )
            if participants
            else none
        )

        sequence_text = (
            "\n".join(
                [
                    f"Language: {sequence['language']}",
                    sequence["code"],
                ]
            )
            if sequence
            else none
        )

        skills_text = (
            "\n\n".join(f"### {skill['name']}\n\n{skill['description']}" for skill in skills) if skills else none
        )

        return self._user.format(
            root=root,
            tree=tree,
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
                raise ValueError("JSON object not found in final response") from error

            return json.loads(match.group(1) or match.group(2))
