from enum import StrEnum
from typing import Any, TypedDict


class TaskResponseTypes(StrEnum):
    LOG = "log"
    ERROR = "error"
    RESULT = "result"


class Actors(StrEnum):
    TASK = "task"
    WORKFLOW = "workflow"
    BUILDER = "builder"


class Actions(StrEnum):
    LIST = "list"
    RUN = "run"
    CANCEL = "cancel"

    GET_STATE = "get_state"

    ADD_ITEM = "add_item"
    MESSAGE = "message"
    COMMENT = "comment"
    SELECT_ITEM = "select_item"
    APPROVE_ITEM = "approve_item"
    APPROVE_SECTION = "approve_section"

    GET_VERSION = "get_version"
    SELECT_VERSION = "select_version"

    BUILD = "build"
    PREVIEW = "preview"
    SAVE = "save"


class ExecutionStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    ERROR = "error"
    HOLD = "hold"
    CANCELLED = "cancelled"


class IPCRequest(TypedDict):
    actor: Actors
    action: Actions
    args: dict[str, Any]
