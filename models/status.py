from enum import StrEnum


class TestResultStatuses(StrEnum):
    PASSED = "PASSED"
    FAILED = "FAILED"


class TaskStatuses(StrEnum):
    HOLD = "HOLD"
    RUNNING = "RUNNING"
    SUCCESS = "SUCCESS"
    ERROR = "ERROR"


class ExecutionStatuses(StrEnum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class IPCResponseStatuses(StrEnum):
    ACCEPTED = "accepted"
    RUNNING = "running"
    COMPLETED = "completed"
    ERROR = "error"
