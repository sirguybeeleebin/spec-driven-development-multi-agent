import ast
import re


class ParticipantsParser:
    def parse(self, text: str) -> list[str]:
        section = re.search(
            r"^# Participants[ \t]*\r?\n"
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
                r"^## (?!#)([^\r\n]+)[ \t]*\r?\n"
                r"(?:[ \t]*\r?\n)*"
                r"(.*?)(?=^## (?!#)[^\r\n]*|\Z)",
                section.group(1),
                re.MULTILINE | re.DOTALL,
            )
        ]


class ParticipantFQNParser:
    def parse(self, text: str) -> str:
        match = re.search(
            r"^### FQN[ \t]*\r?\n"
            r"(?:[ \t]*\r?\n)*"
            r"[ \t]*([^\r\n]+)",
            text,
            re.MULTILINE,
        )
        if match is None:
            raise ValueError("Participant FQN not found")

        return match.group(1).strip()


class ParticipantTypeParser:
    def parse(self, text: str) -> str:
        match = re.search(
            r"^### Role[ \t]*\r?\n"
            r"(?:[ \t]*\r?\n)*"
            r"[ \t]*([^\r\n]+)",
            text,
            re.MULTILINE,
        )
        if match is None:
            raise ValueError("Participant role not found")

        return match.group(1).strip()


class ParticipantDescriptionParser:
    def parse(self, text: str) -> str:
        code = ParticipantInterfaceCodeParser().parse(text)
        tree = ast.parse(code)

        for node in ast.walk(tree):
            if not isinstance(node, ast.ClassDef):
                continue

            docstring = ast.get_docstring(node)
            if docstring is None:
                break

            match = re.search(
                r"^Description:[ \t]*\r?\n"
                r"(.*?)(?=^(?:Steps|Returns):|\Z)",
                docstring,
                re.MULTILINE | re.DOTALL,
            )
            if match is not None:
                return match.group(1).strip()

            break

        raise ValueError("Participant description not found")


class ParticipantStepsParser:
    def parse(self, text: str) -> list[str]:
        code = ParticipantInterfaceCodeParser().parse(text)
        tree = ast.parse(code)
        steps = []

        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue

            docstring = ast.get_docstring(node)
            if docstring is None:
                continue

            match = re.search(
                r"^Steps:[ \t]*\r?\n"
                r"(.*?)(?=^Returns:|\Z)",
                docstring,
                re.MULTILINE | re.DOTALL,
            )
            if match is None:
                continue

            steps.extend(
                item.strip()
                for item in re.findall(
                    r"^[ \t]*-[ \t]+(.+?)\s*$",
                    match.group(1),
                    re.MULTILINE,
                )
            )

        return steps


class ParticipantReturnsParser:
    def parse(self, text: str) -> str | None:
        code = ParticipantInterfaceCodeParser().parse(text)
        tree = ast.parse(code)
        returns = []

        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue

            docstring = ast.get_docstring(node)
            if docstring is None:
                continue

            match = re.search(
                r"^Returns:[ \t]*\r?\n"
                r"(.*?)(?=^(?:Description|Steps):|\Z)",
                docstring,
                re.MULTILINE | re.DOTALL,
            )
            if match is not None:
                value = match.group(1).strip()
                if value:
                    returns.append(value)

        return "\n".join(returns) or None


class ParticipantInterfaceLanguageParser:
    def parse(self, text: str) -> str:
        match = re.search(
            r"^### Interface[ \t]*\r?\n"
            r"(?:[ \t]*\r?\n)*"
            r"[ \t]*(```|~~~)([^\r\n]*)\r?\n",
            text,
            re.MULTILINE,
        )
        if match is None:
            raise ValueError("Participant interface language not found")

        language = match.group(2).strip()
        if not language:
            raise ValueError("Participant interface language not found")

        return language


class ParticipantInterfaceCodeParser:
    def parse(self, text: str) -> str:
        match = re.search(
            r"^### Interface[ \t]*\r?\n"
            r"(?:[ \t]*\r?\n)*"
            r"[ \t]*(```|~~~)[^\r\n]*\r?\n"
            r"(.*?)^[ \t]*\1[ \t]*$",
            text,
            re.MULTILINE | re.DOTALL,
        )
        if match is None:
            raise ValueError("Participant interface code not found")

        return match.group(2).strip()
