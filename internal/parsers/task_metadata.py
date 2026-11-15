import re


class TaskIDParser:
    def parse(self, task: str) -> str:
        match = re.search(
            r"^##[ \t]+ID[ \t]*\r?\n(?:[ \t]*\r?\n)*[ \t]*([^\r\n]+)",
            task,
            re.MULTILINE,
        )

        if match is None:
            raise ValueError("Task ID not found")

        return match.group(1).strip()


class TaskGoalParser:
    def parse(self, task: str) -> str | None:
        match = re.search(
            r"^##[ \t]+Goal[ \t]*\r?\n(?:[ \t]*\r?\n)*(.*?)(?=^#{1,6}[ \t]+|\Z)",
            task,
            re.MULTILINE | re.DOTALL,
        )

        if match is None:
            return None

        goal = match.group(1).strip()
        return goal or None
