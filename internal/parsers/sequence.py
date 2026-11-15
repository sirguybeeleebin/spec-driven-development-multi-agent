import re


class SequenceLanguageParser:
    def parse(self, text: str) -> str | None:
        section = re.search(
            r"^# Sequence[ \t]*\r?\n"
            r"(?:[ \t]*\r?\n)*"
            r"(.*?)(?=^# [^\r\n]*|\Z)",
            text,
            re.MULTILINE | re.DOTALL,
        )
        if section is None:
            return None

        match = re.search(
            r"^[ \t]*(```|~~~)([^\r\n]*)\r?\n",
            section.group(1),
            re.MULTILINE,
        )
        if match is None or not match.group(2).strip():
            raise ValueError("Sequence language not found")

        return match.group(2).strip()


class SequenceCodeParser:
    def parse(self, text: str) -> str | None:
        section = re.search(
            r"^# Sequence[ \t]*\r?\n"
            r"(?:[ \t]*\r?\n)*"
            r"(.*?)(?=^# [^\r\n]*|\Z)",
            text,
            re.MULTILINE | re.DOTALL,
        )
        if section is None:
            return None

        match = re.search(
            r"^[ \t]*(```|~~~)[^\r\n]*\r?\n"
            r"(.*?)^[ \t]*\1[ \t]*$",
            section.group(1),
            re.MULTILINE | re.DOTALL,
        )
        if match is None:
            raise ValueError("Sequence code not found")

        return match.group(2).strip()
