from enum import StrEnum


class TestResultStatuses(StrEnum):
    PASSED = "PASSED"
    FAILED = "FAILED"


class ExecutionStatuses(StrEnum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class TaskStatuses(StrEnum):
    HOLD = "HOLD"
    RUNNING = "RUNNING"
    SUCCESS = "SUCCESS"
    ERROR = "ERROR"
