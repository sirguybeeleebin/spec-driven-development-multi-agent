from __future__ import annotations

import re


def parse_goal(task: str) -> str | None:
    match = re.search(
        r"^#{1,6}[ \t]+Goal[ \t]*\r?\n"
        r"(.*?)"
        r"(?=^#{1,6}[ \t]+|\Z)",
        task,
        re.MULTILINE | re.DOTALL,
    )
    if match is None:
        return None

    goal = match.group(1).strip().replace("\r\n", "\n")
    return goal or None


def parse_task_section(task: str, section: str) -> str:
    match = re.search(
        rf"^(#{{1,6}})[ \t]+{re.escape(section)}[ \t]*\r?\n",
        task,
        re.MULTILINE,
    )
    if match is None:
        return ""

    level = len(match.group(1))
    start = match.end()

    next_section = re.search(
        rf"^#{{1,{level}}}[ \t]+",
        task[start:],
        re.MULTILINE,
    )

    end = start + next_section.start() if next_section else len(task)

    return task[start:end].strip().replace("\r\n", "\n")


def parse_user_response(text: str) -> str:
    return text.strip()
