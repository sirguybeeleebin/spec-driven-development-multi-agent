import re


def parse_task_id(task: str) -> str:
    section = re.search(
        r"^##[ \t]+ID[ \t]*\r?\n"
        r"(.*?)"
        r"(?=^#{1,6}[ \t]+|\Z)",
        task,
        re.MULTILINE | re.DOTALL,
    )
    if section is None:
        raise ValueError("Task ID not found")

    task_id = section.group(1).strip()
    if not task_id:
        raise ValueError("Task ID not found")

    return task_id


def parse_task_goal(task: str) -> str | None:
    match = re.search(
        r"^##[ \t]+Goal[ \t]*\r?\n"
        r"(.*?)"
        r"(?=^#{1,6}[ \t]+|\Z)",
        task,
        re.MULTILINE | re.DOTALL,
    )
    if match is None:
        return None

    goal = match.group(1).strip().replace("\r\n", "\n")
    return goal or None
