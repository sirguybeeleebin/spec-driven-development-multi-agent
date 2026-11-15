from __future__ import annotations

import json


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
        context: dict,
        skills: list[dict],
    ) -> str:
        none = "_(none)_"

        current_gherkin = context["current_gherkin"]
        current_interfaces = context["current_interfaces"]
        sequence = context["sequence"]

        fqns = current_gherkin.get("fqns") or []
        fqns_text = "\n".join(f"- `{fqn}`" for fqn in fqns) if fqns else none

        steps = (
            "\n".join(
                [
                    *(f"Given {step}" for step in current_gherkin.get("given", [])),
                    *(f"When {step}" for step in current_gherkin.get("when", [])),
                    *(f"Then {step}" for step in current_gherkin.get("then", [])),
                ]
            )
            or none
        )

        current_gherkin_text = "\n".join(
            [
                f"## Scenario: {current_gherkin['scenario']}",
                "",
                "### FQNs",
                fqns_text,
                "",
                "### Gherkin",
                steps,
            ]
        )

        interfaces_text = (
            "\n\n".join(
                "\n".join(
                    [
                        f"## Interface: `{participant['fqn']}`",
                        f"Type: `{participant['type']}`",
                        f"Description: {participant['description']}",
                        "Steps:",
                        ("\n".join(f"- {step}" for step in participant["steps"]) if participant.get("steps") else none),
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
            current_gherkin=current_gherkin_text,
            current_interfaces=interfaces_text,
            sequence=sequence_text,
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
