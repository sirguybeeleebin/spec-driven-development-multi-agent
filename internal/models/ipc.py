from enum import StrEnum


class Actors(StrEnum):
    SYSTEM = "system"
    TASK = "task"
    WORKFLOW = "workflow"
    EXECUTION = "execution"
    SPECIFICATION = "specification"


class SystemActions(StrEnum):
    CHECK = "check"


class TaskActions(StrEnum):
    ADD = "add"
    BUILD = "build"
    RUN = "run"


class WorkflowActions(StrEnum):
    RUN = "run"


class ExecutionActions(StrEnum):
    ADD = "add"
    CANCEL = "cancel"
    GET = "get"
    LIST = "list"


class SpecificationActions(StrEnum):
    LIST = "list"
    GET = "get"
    DELETE = "delete"
    GET_STATE = "get_state"
    SELECT_NODE = "select_node"
    GET_NODE = "get_node"
    ADD_NODE = "add_node"
    DELETE_NODE = "delete_node"
    UPDATE_LEAF = "update_leaf"
    APPROVE_LEAF = "approve_leaf"
    SEND_MESSAGE = "send_message"
    PREVIEW = "preview"
    SAVE = "save"


class MessageTypes(StrEnum):
    REQUEST = "request"
    RESPONSE = "response"
    EVENT = "event"
    ERROR = "error"
