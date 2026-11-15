from enum import StrEnum


class Agents(StrEnum):
    SYSTEM_DESIGNER = "system_designer"
    TASK_DESIGNER = "task_designer"
    RESEARCHER = "researcher"
    IMPLEMENTER = "implementer"
    TESTER = "tester"
    FIXER = "fixer"
