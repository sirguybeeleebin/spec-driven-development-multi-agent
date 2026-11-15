from enum import StrEnum


class CLICommands(StrEnum):
    INFO = "info"
    TASK = "task"
    WORKFLOW = "workflow"
    EXECUTION = "execution"
    SYSTEM = "system"
    SYSTEM_DESIGN = "system_design"


class ServerCommands(StrEnum):
    RUN = "run"
