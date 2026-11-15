from __future__ import annotations

import re


def parse_sequence_language(text: str) -> str | None:
    section = re.search(
        r"^# Sequence[ \t]*\r?\n"
        r"(?:[ \t]*\r?\n)*"
        r"(.*?)(?=^# [^\r\n]*|\Z)",
        text,
        re.MULTILINE | re.DOTALL,
    )
    if section is None or not section.group(1).strip():
        return None

    match = re.search(
        r"^[ \t]*(```|~~~)([^\r\n]*)\r?\n",
        section.group(1),
        re.MULTILINE,
    )
    if match is None or not match.group(2).strip():
        raise ValueError("Sequence language not found")

    return match.group(2).strip()


def parse_sequence_code(text: str) -> str | None:
    section = re.search(
        r"^# Sequence[ \t]*\r?\n"
        r"(?:[ \t]*\r?\n)*"
        r"(.*?)(?=^# [^\r\n]*|\Z)",
        text,
        re.MULTILINE | re.DOTALL,
    )
    if section is None or not section.group(1).strip():
        return None

    match = re.search(
        r"^[ \t]*(```|~~~)[^\r\n]*\r?\n"
        r"(.*?)^[ \t]*\1[ \t]*\r?$",
        section.group(1),
        re.MULTILINE | re.DOTALL,
    )
    if match is None:
        raise ValueError("Sequence code not found")

    return match.group(2).strip().replace("\r\n", "\n")
