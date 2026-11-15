import re


class TaskSectionParser:
    def parse(self, task: str, section: str) -> str:
        match = re.search(
            rf"^#{{1,6}}\s+{re.escape(section)}\s*\n(.*?)(?=^#{{1,6}}\s|\Z)",
            task,
            re.MULTILINE | re.DOTALL,
        )

        if match is None:
            return ""

        return match.group(1).strip()
