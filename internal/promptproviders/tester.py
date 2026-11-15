from __future__ import annotations

import json
import re


class TesterAgentPromptProvider:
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
        current_gherkin: dict,
        current_interfaces: list[dict],
        sequence: dict,
        skills: list[dict],
    ) -> str:
        none = "_(none)_"

        fqns_text = "\n".join(f"- `{fqn}`" for fqn in current_gherkin["fqns"]) if current_gherkin["fqns"] else none

        steps = "\n".join(
            [
                *(f"Given {step}" for step in current_gherkin["given"]),
                *(f"When {step}" for step in current_gherkin["when"]),
                *(f"Then {step}" for step in current_gherkin["then"]),
            ]
        )

        current_gherkin_text = (
            f"## Scenario: {current_gherkin['scenario']}\n\n### FQNs\n{fqns_text}\n\n### Gherkin\n{steps}"
        )

        interfaces_text = (
            "\n\n".join(
                "\n".join(
                    [
                        f"## Interface: `{participant['fqn']}`",
                        f"Type: `{participant['type']}`",
                        f"Description: {participant['description']}",
                        "Steps:",
                        ("\n".join(f"- {step}" for step in participant["steps"]) if participant["steps"] else none),
                        f"Returns: {participant.get('returns') or none}",
                        f"Language: {participant['interface']['language']}",
                        participant["interface"]["code"],
                    ]
                )
                for participant in current_interfaces
            )
            if current_interfaces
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
            "\n\n".join(f"## Skill: {skill['name']}\n\n{skill['description']}" for skill in skills) if skills else none
        )

        return self._user.format(
            root=root,
            current_gherkin=current_gherkin_text,
            current_interfaces=interfaces_text,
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
