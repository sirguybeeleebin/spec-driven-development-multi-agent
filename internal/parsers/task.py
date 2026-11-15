from __future__ import annotations

import re


class TaskParser:
    def parse(self, text: str) -> dict:
        goal_match = re.search(
            r"^# Goal\s*\n(.*?)"
            r"(?=^# Participants\s*$)",
            text,
            re.MULTILINE | re.DOTALL,
        )
        if goal_match is None:
            raise ValueError("Missing # Goal section")

        participants_match = re.search(
            r"^# Participants\s*\n(.*?)"
            r"(?=^# Sequence\s*$)",
            text,
            re.MULTILINE | re.DOTALL,
        )
        if participants_match is None:
            raise ValueError("Missing # Participants section")

        participant_pattern = re.compile(
            r"^## FQN\s*\n"
            r"(.*?)\n+"
            r"^## Role\s*\n"
            r"(.*?)\n+"
            r"^## Interface\s*\n"
            r"```python\s*\n"
            r"(.*?)\n"
            r"```\s*$",
            re.MULTILINE | re.DOTALL,
        )

        participants = [
            {
                "fqn": match.group(1).strip(),
                "role": match.group(2).strip(),
                "interface": match.group(3),
            }
            for match in participant_pattern.finditer(participants_match.group(1))
        ]

        if not participants:
            raise ValueError("No participants found")

        sequence_match = re.search(
            r"^# Sequence\s*\n"
            r"```mermaid\s*\n"
            r"(.*?)\n"
            r"```\s*",
            text,
            re.MULTILINE | re.DOTALL,
        )
        if sequence_match is None:
            raise ValueError("Missing Mermaid sequence")

        gherkins_match = re.search(
            r"^# Gherkins\s*\n(.*)$",
            text,
            re.MULTILINE | re.DOTALL,
        )
        if gherkins_match is None:
            raise ValueError("Missing # Gherkins section")

        scenario_pattern = re.compile(
            r"^## Scenario: (.*?)\s*\n"
            r"^### FQNs\s*\n"
            r"(.*?)\n+"
            r"^### Gherkin\s*\n"
            r"```gherkin\s*\n"
            r"(.*?)\n"
            r"```",
            re.MULTILINE | re.DOTALL,
        )

        gherkin_scenarios = []

        for match in scenario_pattern.finditer(gherkins_match.group(1)):
            fqns = [line.removeprefix("- ").strip() for line in match.group(2).splitlines() if line.strip()]

            gherkin_lines = [line.strip() for line in match.group(3).splitlines() if line.strip()]

            gherkin = {
                "given": [],
                "when": [],
                "then": [],
            }

            current_step = None

            for line in gherkin_lines:
                if line.startswith("Given "):
                    current_step = "given"
                    gherkin[current_step].append(line[6:])
                elif line.startswith("When "):
                    current_step = "when"
                    gherkin[current_step].append(line[5:])
                elif line.startswith("Then "):
                    current_step = "then"
                    gherkin[current_step].append(line[5:])
                elif line.startswith("And "):
                    if current_step is None:
                        raise ValueError("And step without a preceding step")
                    gherkin[current_step].append(line[4:])
                else:
                    raise ValueError(f"Invalid Gherkin step: {line}")

            gherkin_scenarios.append(
                {
                    "name": match.group(1).strip(),
                    "fqns": fqns,
                    "gherkin": gherkin,
                }
            )

        if not gherkin_scenarios:
            raise ValueError("No Gherkin scenarios found")

        return {
            "goal": goal_match.group(1).strip(),
            "participants": participants,
            "sequence": sequence_match.group(1),
            "gherkins": gherkin_scenarios,
        }
