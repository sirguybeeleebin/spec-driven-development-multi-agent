from __future__ import annotations

import re


def parse_gherkin_scenarios(text: str) -> list[str]:
    section = re.search(
        r"^# Gherkins[ \t]*\r?\n"
        r"(.*?)"
        r"(?=^# [^\r\n]*|\Z)",
        text,
        re.MULTILINE | re.DOTALL,
    )
    if section is None:
        return []

    return [
        match.group(0).strip()
        for match in re.finditer(
            r"^## Scenario:[^\r\n]*[ \t]*\r?\n"
            r"(.*?)"
            r"(?=^## Scenario:|\Z)",
            section.group(1),
            re.MULTILINE | re.DOTALL,
        )
    ]


def parse_gherkin_scenario(text: str) -> str:
    match = re.search(
        r"^## Scenario:[ \t]*(.+?)[ \t]*$",
        text,
        re.MULTILINE,
    )
    if match is None:
        return ""

    return match.group(1).strip().strip("*").strip()


def parse_gherkin_fqns(text: str) -> list[str]:
    match = re.search(
        r"^### FQNs[ \t]*\r?\n"
        r"(.*?)"
        r"(?=^### [^\r\n]*|\Z)",
        text,
        re.MULTILINE | re.DOTALL,
    )
    if match is None:
        return []

    return [
        item.strip().strip("`")
        for item in re.findall(
            r"^[ \t]*-[ \t]+(.+?)\s*$",
            match.group(1),
            re.MULTILINE,
        )
    ]


def parse_gherkin_given(text: str) -> list[str]:
    match = re.search(
        r"^### Gherkin[ \t]*\r?\n"
        r"(?:[ \t]*\r?\n)*"
        r"[ \t]*(\`\`\`|\~\~\~)[^\r\n]*\r?\n"
        r"(.*?)^[ \t]*\1[ \t]*\r?$",
        text,
        re.MULTILINE | re.DOTALL,
    )
    if match is None:
        return []

    steps = []

    for line in match.group(2).splitlines():
        line = line.strip()

        if re.match(r"^(When|Then)\s+", line):
            break

        step = re.match(r"^(Given|And)\s+(.+)$", line)
        if step is not None:
            steps.append(step.group(2).strip())

    return steps


def parse_gherkin_when(text: str) -> list[str]:
    match = re.search(
        r"^### Gherkin[ \t]*\r?\n"
        r"(?:[ \t]*\r?\n)*"
        r"[ \t]*(\`\`\`|\~\~\~)[^\r\n]*\r?\n"
        r"(.*?)^[ \t]*\1[ \t]*\r?$",
        text,
        re.MULTILINE | re.DOTALL,
    )
    if match is None:
        return []

    steps = []
    started = False

    for line in match.group(2).splitlines():
        line = line.strip()

        if re.match(r"^Then\s+", line):
            break

        step = re.match(r"^(When|And)\s+(.+)$", line)
        if step is not None:
            if step.group(1) == "When":
                started = True

            if started:
                steps.append(step.group(2).strip())

    return steps


def parse_gherkin_then(text: str) -> list[str]:
    match = re.search(
        r"^### Gherkin[ \t]*\r?\n"
        r"(?:[ \t]*\r?\n)*"
        r"[ \t]*(\`\`\`|\~\~\~)[^\r\n]*\r?\n"
        r"(.*?)^[ \t]*\1[ \t]*\r?$",
        text,
        re.MULTILINE | re.DOTALL,
    )
    if match is None:
        return []

    steps = []
    started = False

    for line in match.group(2).splitlines():
        line = line.strip()

        step = re.match(r"^(Then|And)\s+(.+)$", line)
        if step is not None:
            if step.group(1) == "Then":
                started = True

            if started:
                steps.append(step.group(2).strip())

    return steps
