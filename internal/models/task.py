from enum import StrEnum
from typing import TypedDict


class TaskData(TypedDict):
    id: str
    goal: str


class InterfaceData(TypedDict):
    language: str
    code: str


class ParticipantData(TypedDict):
    fqn: str
    type: str
    description: str
    steps: list[str]
    interface: InterfaceData
    returns: str


class SequenceData(TypedDict):
    language: str
    code: str


class GherkinData(TypedDict):
    scenario: str
    fqn: list[str]
    given: list[str]
    when: list[str]
    then: list[str]


class Task(TypedDict):
    task: TaskData
    participants: list[ParticipantData]
    sequence: SequenceData
    gherkin: list[GherkinData]


class TaskStatus(StrEnum):
    SUCCESS = "success"
    ERROR = "error"
    HOLD = "hold"


class TaskSections(StrEnum):
    ID = "ID"
    GOAL = "Goal"
    PARTICIPANTS = "Participants"
    SEQUENCE = "Sequence"
    GHERKINS = "Gherkins"


class TaskBuildActions(StrEnum):
    ADD_ITEM = "add_item"
    MESSAGE = "message"
    SELECT_ITEM = "select_item"
    APPROVE_ITEM = "approve_item"
    APPROVE_SECTION = "approve_section"
    BUILD = "build"
    PREVIEW = "preview"
    GET_STATE = "get_state"


class TaskSectionStatuses(StrEnum):
    DESCRIPTION_REQUIRED = "DESCRIPTION_REQUIRED"
    REVIEW_REQUIRED = "REVIEW_REQUIRED"
    COMPLETED = "COMPLETED"
