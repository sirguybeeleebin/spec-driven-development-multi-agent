from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


class MessageTypes(StrEnum):
    REQUEST = "request"
    RESPONSE = "response"
    EVENT = "event"
    ERROR = "error"


class ComponentTypes(StrEnum):
    COMPONENT = "component"
    FIELD = "field"


@dataclass(slots=True)
class ChatMessage:
    role: str
    content: str


@dataclass(slots=True)
class Component:
    id: str
    type: ComponentTypes
    name: str
    definition_path: str
    value: dict[str, Any] = field(default_factory=dict)
    children: list[Component] = field(default_factory=list)
    messages: list[ChatMessage] = field(default_factory=list)
    approved: bool = False


@dataclass(slots=True)
class Specification:
    id: str
    name: str
    children: list[Component] = field(default_factory=list)


ComponentContext = Specification | Component


@dataclass(slots=True)
class Loading:
    content: str


@dataclass(slots=True)
class Loaded:
    specification: Specification


@dataclass(slots=True)
class LoadFailed:
    error: str


@dataclass(slots=True)
class ComponentSelecting:
    content: str


@dataclass(slots=True)
class ComponentSelected:
    component: Component


@dataclass(slots=True)
class ComponentSelectionFailed:
    error: str


@dataclass(slots=True)
class ComponentAdding:
    content: str


@dataclass(slots=True)
class ComponentAdded:
    component: Component
    specification: Specification


@dataclass(slots=True)
class ComponentAdditionFailed:
    error: str


@dataclass(slots=True)
class ComponentDeleting:
    content: str


@dataclass(slots=True)
class ComponentDeleted:
    component_id: str
    specification: Specification


@dataclass(slots=True)
class ComponentDeletionFailed:
    error: str


@dataclass(slots=True)
class ComponentUpdating:
    content: str


@dataclass(slots=True)
class ComponentUpdated:
    component: Component
    specification: Specification


@dataclass(slots=True)
class ComponentUpdateFailed:
    error: str


@dataclass(slots=True)
class ComponentApproving:
    content: str


@dataclass(slots=True)
class ComponentApproved:
    component: Component
    specification: Specification


@dataclass(slots=True)
class ComponentApprovalFailed:
    error: str


@dataclass(slots=True)
class ChatContentReceived:
    content: str


@dataclass(slots=True)
class ChatMessageReceived:
    message: ChatMessage


@dataclass(slots=True)
class ChatComponentUpdated:
    component: Component
    specification: Specification


@dataclass(slots=True)
class ChatMessageFailed:
    error: str


@dataclass(slots=True)
class Preview:
    markdown: str


@dataclass(slots=True)
class PreviewGenerating:
    content: str


@dataclass(slots=True)
class PreviewGenerated:
    preview: Preview


@dataclass(slots=True)
class PreviewGenerationFailed:
    error: str


@dataclass(slots=True)
class Saving:
    content: str


@dataclass(slots=True)
class Saved:
    specification_id: str


@dataclass(slots=True)
class SaveFailed:
    error: str
