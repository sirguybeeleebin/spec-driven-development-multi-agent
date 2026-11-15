import re


class GherkinScenariosParser:
    def parse(self, text: str) -> list[str]:
        section = re.search(
            r"^# Gherkins[ \t]*\r?\n"
            r"(?:[ \t]*\r?\n)*"
            r"(.*?)(?=^# [^\r\n]*|\Z)",
            text,
            re.MULTILINE | re.DOTALL,
        )
        if section is None:
            return []

        return [
            match.group(0).strip()
            for match in re.finditer(
                r"^## Scenario:[^\r\n]*\r?\n"
                r"(.*?)(?=^## Scenario:|\Z)",
                section.group(1),
                re.MULTILINE | re.DOTALL,
            )
        ]


class GherkinScenarioParser:
    def parse(self, text: str) -> str:
        match = re.search(
            r"^## Scenario:[ \t]*(.+?)[ \t]*$",
            text,
            re.MULTILINE,
        )
        if match is None:
            return ""

        return match.group(1).strip()


class GherkinFQNsParser:
    def parse(self, text: str) -> list[str]:
        match = re.search(
            r"^### FQNs[ \t]*\r?\n"
            r"(?:[ \t]*\r?\n)*"
            r"(.*?)(?=^### [^\r\n]*|\Z)",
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


class GherkinGivenParser:
    def parse(self, text: str) -> list[str]:
        match = re.search(
            r"^### Gherkin[ \t]*\r?\n"
            r"(?:[ \t]*\r?\n)*"
            r"[ \t]*(```|~~~)[^\r\n]*\r?\n"
            r"(.*?)^[ \t]*\1[ \t]*$",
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


class GherkinWhenParser:
    def parse(self, text: str) -> list[str]:
        match = re.search(
            r"^### Gherkin[ \t]*\r?\n"
            r"(?:[ \t]*\r?\n)*"
            r"[ \t]*(```|~~~)[^\r\n]*\r?\n"
            r"(.*?)^[ \t]*\1[ \t]*$",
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


class GherkinThenParser:
    def parse(self, text: str) -> list[str]:
        match = re.search(
            r"^### Gherkin[ \t]*\r?\n"
            r"(?:[ \t]*\r?\n)*"
            r"[ \t]*(```|~~~)[^\r\n]*\r?\n"
            r"(.*?)^[ \t]*\1[ \t]*$",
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
