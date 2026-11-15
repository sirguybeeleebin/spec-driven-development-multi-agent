import re


def parse_task_section(task: str, section: str) -> str:
    match = re.search(
        rf"^#{{1,6}}[ \t]+{re.escape(section)}[ \t]*\r?\n"
        rf"(.*?)(?=^#{{1,6}}[ \t]+|\Z)",
        task,
        re.MULTILINE | re.DOTALL,
    )

    if match is None:
        return ""

    return match.group(1).strip().replace("\r\n", "\n")
