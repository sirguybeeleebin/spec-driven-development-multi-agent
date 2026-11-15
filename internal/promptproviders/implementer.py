from __future__ import annotations

import json
import re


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
        root: str,
        goal: str,
        current_fqn: str,
        current_interface: dict,
        related_interfaces: list[dict],
        sequence: dict,
        constitution: str,
        researcher_agent_results: dict,
        skills: list[dict],
    ) -> str:
        related_interfaces_text = (
            "\n\n".join(
                "\n".join(
                    [
                        f"### `{participant['fqn']}`",
                        f"Type: `{participant['type']}`",
                        f"Description: {participant['description']}",
                        "Steps:",
                        (
                            "\n".join(f"- {step}" for step in participant["steps"])
                            if participant["steps"]
                            else "_(none)_"
                        ),
                        f"Returns: {participant.get('returns') or '_ (none) _'}",
                        f"Language: {participant['interface']['language']}",
                        participant["interface"]["code"],
                    ]
                )
                for participant in related_interfaces
            )
            if related_interfaces
            else "_(none)_"
        )

        sequence_text = (
            "\n".join(
                [
                    f"Language: {sequence['language']}",
                    sequence["code"],
                ]
            )
            if sequence
            else "_(none)_"
        )

        skills_text = (
            "\n\n".join(f"### {skill['name']}\n\n{skill['description']}" for skill in skills) if skills else "_(none)_"
        )

        return self._user.format(
            root=root,
            goal=goal,
            current_fqn=current_fqn,
            current_interface=current_interface,
            related_interfaces=related_interfaces_text,
            sequence=sequence_text,
            constitution=constitution,
            researcher_agent_results=json.dumps(
                researcher_agent_results,
                ensure_ascii=False,
                indent=2,
            ),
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
