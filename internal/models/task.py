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
    IDLE = "idle"
    RUNNING = "running"
    SUCCESS = "success"
    ERROR = "error"
    HOLD = "hold"
