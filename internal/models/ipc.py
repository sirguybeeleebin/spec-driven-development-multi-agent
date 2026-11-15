from enum import StrEnum


class Actors(StrEnum):
    SYSTEM = "system"
    TASK = "task"
    WORKFLOW = "workflow"
    BUILDER = "builder"


class Actions(StrEnum):
    CHECK = "check"

    LIST = "list"
    RUN = "run"
    CANCEL = "cancel"

    GET_STATE = "get_state"
    ADD_ITEM = "add_item"
    DELETE_ITEM = "delete_item"
    MESSAGE = "message"
    SELECT_ITEM = "select_item"
    APPROVE_ITEM = "approve_item"
    APPROVE_SECTION = "approve_section"
    PREVIEW = "preview"
    BUILD = "build"
    SAVE = "save"


class MessageTypes(StrEnum):
    RESPONSE = "response"
    EVENT = "event"
    ERROR = "error"


class CLICommands(StrEnum):
    INFO = "info"
    INIT = "init"
    TASK = "task"
    WORKFLOW = "workflow"
    BUILD = "build"


class CLIActions(StrEnum):
    LIST = "list"
    RUN = "run"
    CANCEL = "cancel"
