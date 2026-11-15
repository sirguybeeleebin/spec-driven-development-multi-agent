from __future__ import annotations

import re
import textwrap


class TaskParser:
    def parse(self, text: str) -> dict:
        def heading(line: str) -> tuple[int, str] | None:
            match = re.match(
                r"^\s*(#{1,6})\s+(.+?)\s*$",
                line,
            )
            if match is None:
                return None

            title = match.group(2).strip()

            return len(match.group(1)), title

        def sections(lines: list[str], level: int) -> list[tuple[str, list[str]]]:
            result = []
            current_name = None
            current_lines = []

            for line in lines:
                current_heading = heading(line)

                if current_heading is not None and current_heading[0] == level:
                    if current_name is not None:
                        result.append((current_name, current_lines))

                    current_name = current_heading[1]
                    current_lines = []
                    continue

                if current_name is not None:
                    current_lines.append(line)

            if current_name is not None:
                result.append((current_name, current_lines))

            return result

        def value(lines: list[str]) -> str:
            content = "\n".join(lines).strip()

            match = re.search(
                r"```[^\n]*\n(.*?)\n```",
                content,
                re.DOTALL,
            )
            if match is not None:
                return textwrap.dedent(match.group(1)).strip()

            return content

        def inline_value(lines: list[str]) -> str:
            content = value(lines)

            match = re.search(r"`([^`]+)`", content)
            if match is not None:
                return match.group(1).strip()

            return content.strip()

        def list_values(lines: list[str]) -> list[str]:
            result = []

            for line in lines:
                match = re.match(r"^\s*[-*]\s+(.+?)\s*$", line)
                if match is None:
                    continue

                item = match.group(1).strip()
                item = re.sub(r"`([^`]+)`", r"\1", item)
                result.append(item)

            return result

        def parse_participants(lines: list[str]) -> list[dict]:
            result = []

            for _, participant_lines in sections(lines, 3):
                fields = sections(participant_lines, 4)
                participant = {}

                for name, field_lines in fields:
                    field_name = name.strip().lower()

                    if field_name == "fqn":
                        participant["fqn"] = inline_value(field_lines)
                    elif field_name == "role":
                        participant["role"] = inline_value(field_lines)
                    elif field_name in {
                        "interface",
                        "definition",
                        "description",
                    }:
                        participant[field_name] = value(field_lines)

                if participant:
                    result.append({"participant": participant})

            return result

        def parse_diagrams(lines: list[str]) -> list[dict]:
            result = []

            for name, diagram_lines in sections(lines, 3):
                diagram_name = name.strip().lower().replace(" ", "_")

                if diagram_name in {"sequence_diagram", "activity_diagram"}:
                    result.append({diagram_name: value(diagram_lines)})

            return result

        def parse_gherkins(lines: list[str]) -> list[dict]:
            result = []

            for name, scenario_lines in sections(lines, 3):
                match = re.match(r"^Scenario:\s*(.+)$", name.strip())
                if match is None:
                    continue

                scenario = {"scenario": match.group(1).strip()}

                for field_name, field_lines in sections(scenario_lines, 4):
                    normalized_name = field_name.strip().lower()

                    if normalized_name == "fqn":
                        scenario["fqns"] = list_values(field_lines)
                    elif normalized_name in {"given", "when", "then"}:
                        scenario[normalized_name] = list_values(field_lines)

                result.append(scenario)

            return result

        result = {}
        root_sections = sections(text.splitlines(), 1)

        for task_name, task_lines in root_sections:
            task = {}

            for section_name, section_lines in sections(task_lines, 2):
                normalized_name = section_name.strip().lower()

                if normalized_name == "goal":
                    task["goal"] = value(section_lines)
                elif normalized_name == "participants":
                    task["participants"] = parse_participants(section_lines)
                elif normalized_name == "diagrams":
                    task["diagrams"] = parse_diagrams(section_lines)
                elif normalized_name == "gherkins":
                    task["gherkins"] = parse_gherkins(section_lines)

            result[task_name] = task

        return result
