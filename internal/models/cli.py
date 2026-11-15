from enum import StrEnum


class TaskSectionActions(StrEnum):
    START = "start"
    DESCRIBE = "describe"
    REVISE = "revise"
    APPROVE = "approve"


class TaskSectionStatuses(StrEnum):
    DESCRIPTION_REQUIRED = "DESCRIPTION_REQUIRED"
    REVIEW_REQUIRED = "REVIEW_REQUIRED"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
