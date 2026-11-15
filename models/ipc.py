from enum import StrEnum


class Actors(StrEnum):
    SYSTEM = "system"
    SYSTEM_DESIGNER = "system_designer"
    TASK = "task"
    WORKFLOW = "workflow"
    EXECUTION = "execution"


class SystemActions(StrEnum):
    CHECK = "check"


class SystemDesigners(StrEnum):
    TASK = "task"
    SYSTEM = "system"


class TaskActions(StrEnum):
    ADD = "add"
    RUN = "run"


class TaskGraphActions(StrEnum):
    RUN = "run"


class ExecutionActions(StrEnum):
    CANCEL = "cancel"
    LIST = "list"


class SystemDesignActions(StrEnum):
    GET_STATE = "get_state"
    GET_COMPONENT = "get_component"
    GET_PARENT_COMPONENT = "get_parent_component"
    ADD_COMPONENT = "add_component"
    DELETE_COMPONENT = "delete_component"
    UPDATE_COMPONENT = "update_component"
    APPROVE_COMPONENT = "approve_component"
    SEND_MESSAGE = "send_message"
    PREVIEW = "preview"
    SAVE = "save"


class MessageTypes(StrEnum):
    REQUEST = "request"
    RESPONSE = "response"
    EVENT = "event"
    ERROR = "error"
