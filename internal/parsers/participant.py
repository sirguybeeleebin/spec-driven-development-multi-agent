from __future__ import annotations

import ast
import re


def parse_participants(text: str) -> list[str]:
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


def parse_participant_fqn(text: str) -> str:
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


def parse_participant_type(text: str) -> str:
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


def parse_participant_description(text: str) -> str:
    code = parse_participant_interface_code(text)
    tree = ast.parse(code)

    for node in ast.walk(tree):
        if not isinstance(node, ast.ClassDef):
            continue

        docstring = ast.get_docstring(node)
        if docstring is None:
            continue

        match = re.search(
            r"^Description:[ \t]*\r?\n"
            r"(.*?)(?=^(?:Steps|Returns):|\Z)",
            docstring,
            re.MULTILINE | re.DOTALL,
        )
        if match is not None:
            return match.group(1).strip()

    raise ValueError("Participant description not found")


def parse_participant_steps(text: str) -> list[str]:
    code = parse_participant_interface_code(text)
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


def parse_participant_returns(text: str) -> str | None:
    code = parse_participant_interface_code(text)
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


def parse_participant_interface_language(text: str) -> str:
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


def parse_participant_interface_code(text: str) -> str:
    match = re.search(
        r"^### Interface[ \t]*\r?\n"
        r"(?:[ \t]*\r?\n)*"
        r"[ \t]*(```|~~~)[^\r\n]+\r?\n"
        r"(.*?)^[ \t]*\1[ \t]*\r?$",
        text,
        re.MULTILINE | re.DOTALL,
    )
    if match is None:
        raise ValueError("Participant interface code not found")

    return match.group(2).strip().replace("\r\n", "\n")
