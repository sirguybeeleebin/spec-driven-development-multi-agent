from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any, Protocol

from models import (
    ChatComponentUpdated,
    ChatContentReceived,
    ChatMessage,
    ChatMessageFailed,
    ChatMessageReceived,
    Component,
    ComponentAdded,
    ComponentAdding,
    ComponentAdditionFailed,
    ComponentApprovalFailed,
    ComponentApproved,
    ComponentApproving,
    ComponentDeleted,
    ComponentDeleting,
    ComponentDeletionFailed,
    ComponentSelected,
    ComponentSelecting,
    ComponentSelectionFailed,
    ComponentTypes,
    ComponentUpdated,
    ComponentUpdateFailed,
    ComponentUpdating,
    Loaded,
    LoadFailed,
    Loading,
    MessageTypes,
    Preview,
    PreviewGenerated,
    PreviewGenerating,
    PreviewGenerationFailed,
    Saved,
    SaveFailed,
    Saving,
    Specification,
)


class SystemDesignGetStateClient(Protocol):
    async def execute(
        self,
        specification_id: str,
    ) -> AsyncIterator[dict]: ...


class SystemDesignGetComponentClient(Protocol):
    async def execute(
        self,
        specification_id: str,
        component_id: str,
    ) -> AsyncIterator[dict]: ...


class SystemDesignGetParentComponentClient(Protocol):
    async def execute(
        self,
        specification_id: str,
        component_id: str,
    ) -> AsyncIterator[dict]: ...


class SystemDesignAddComponentClient(Protocol):
    async def execute(
        self,
        specification_id: str,
        parent_component_id: str,
        component_id: str,
        component_type: ComponentTypes,
        name: str,
    ) -> AsyncIterator[dict]: ...


class SystemDesignDeleteComponentClient(Protocol):
    async def execute(
        self,
        specification_id: str,
        component_id: str,
    ) -> AsyncIterator[dict]: ...


class SystemDesignUpdateComponentClient(Protocol):
    async def execute(
        self,
        specification_id: str,
        component_id: str,
        value: dict,
    ) -> AsyncIterator[dict]: ...


class SystemDesignApproveComponentClient(Protocol):
    async def execute(
        self,
        specification_id: str,
        component_id: str,
    ) -> AsyncIterator[dict]: ...


class SystemDesignSendMessageClient(Protocol):
    async def execute(
        self,
        specification_id: str,
        component_id: str,
        message: str,
    ) -> AsyncIterator[dict]: ...


class SystemDesignPreviewClient(Protocol):
    async def execute(
        self,
        specification_id: str,
    ) -> AsyncIterator[dict]: ...


class SystemDesignSaveClient(Protocol):
    async def execute(
        self,
        specification_id: str,
    ) -> AsyncIterator[dict]: ...


class Constructor:
    def __init__(
        self,
        specification_id: str,
        get_state_client: SystemDesignGetStateClient,
        get_component_client: SystemDesignGetComponentClient,
        get_parent_component_client: SystemDesignGetParentComponentClient,
        add_component_client: SystemDesignAddComponentClient,
        delete_component_client: SystemDesignDeleteComponentClient,
        update_component_client: SystemDesignUpdateComponentClient,
        approve_component_client: SystemDesignApproveComponentClient,
        send_message_client: SystemDesignSendMessageClient,
        preview_client: SystemDesignPreviewClient,
        save_client: SystemDesignSaveClient,
    ) -> None:
        self._specification_id = specification_id
        self._get_state_client = get_state_client
        self._get_component_client = get_component_client
        self._get_parent_component_client = get_parent_component_client
        self._add_component_client = add_component_client
        self._delete_component_client = delete_component_client
        self._update_component_client = update_component_client
        self._approve_component_client = approve_component_client
        self._send_message_client = send_message_client
        self._preview_client = preview_client
        self._save_client = save_client

    async def load(
        self,
    ) -> AsyncIterator[Loading | Loaded | LoadFailed]:
        def component(data: dict) -> Component:
            return Component(
                id=data["id"],
                type=ComponentTypes(data["type"]),
                name=data["name"],
                definition_path=data["definition_path"],
                value=data["value"],
                children=[component(child) for child in data["children"]],
                messages=[
                    ChatMessage(
                        role=message["role"],
                        content=message["content"],
                    )
                    for message in data["messages"]
                ],
                approved=data["approved"],
            )

        def specification(data: dict) -> Specification:
            return Specification(
                id=data["id"],
                name=data["name"],
                children=[component(child) for child in data["children"]],
            )

        try:
            completed = False

            async for message in self._get_state_client.execute(
                self._specification_id,
            ):
                match MessageTypes(message["type"]):
                    case MessageTypes.ERROR:
                        yield LoadFailed(message["error"])
                        return

                    case MessageTypes.EVENT:
                        yield Loading(message["content"])

                    case MessageTypes.RESPONSE:
                        yield Loaded(specification(message["specification"]))
                        completed = True
                        return

            if not completed:
                yield LoadFailed(
                    "Get state completed without a response.",
                )

        except Exception as error:
            yield LoadFailed(str(error))

    async def get_component(
        self,
        component_id: str,
    ) -> AsyncIterator[ComponentSelecting | ComponentSelected | ComponentSelectionFailed]:
        def component(data: dict) -> Component:
            return Component(
                id=data["id"],
                type=ComponentTypes(data["type"]),
                name=data["name"],
                definition_path=data["definition_path"],
                value=data["value"],
                children=[component(child) for child in data["children"]],
                messages=[
                    ChatMessage(
                        role=message["role"],
                        content=message["content"],
                    )
                    for message in data["messages"]
                ],
                approved=data["approved"],
            )

        try:
            completed = False

            async for message in self._get_component_client.execute(
                self._specification_id,
                component_id,
            ):
                match MessageTypes(message["type"]):
                    case MessageTypes.ERROR:
                        yield ComponentSelectionFailed(message["error"])
                        return

                    case MessageTypes.EVENT:
                        yield ComponentSelecting(message["content"])

                    case MessageTypes.RESPONSE:
                        selected_component = component(message["component"])

                        if selected_component.id != component_id:
                            yield ComponentSelectionFailed(
                                f"Unexpected component: {selected_component.id}",
                            )
                            return

                        yield ComponentSelected(selected_component)
                        completed = True
                        return

            if not completed:
                yield ComponentSelectionFailed(
                    "Get component completed without a response.",
                )

        except Exception as error:
            yield ComponentSelectionFailed(str(error))

    async def get_parent_component_id(
        self,
        component_id: str,
    ) -> str | None:
        async for message in self._get_parent_component_client.execute(
            self._specification_id,
            component_id,
        ):
            match MessageTypes(message["type"]):
                case MessageTypes.ERROR:
                    raise RuntimeError(message["error"])

                case MessageTypes.RESPONSE:
                    return message["parent_component_id"]

        raise RuntimeError(
            "Get parent component completed without a response.",
        )

    async def add_component(
        self,
        parent_component_id: str,
        component_id: str,
        component_type: ComponentTypes,
        name: str,
    ) -> AsyncIterator[ComponentAdding | ComponentAdded | ComponentAdditionFailed]:
        def component(data: dict) -> Component:
            return Component(
                id=data["id"],
                type=ComponentTypes(data["type"]),
                name=data["name"],
                definition_path=data["definition_path"],
                value=data["value"],
                children=[component(child) for child in data["children"]],
                messages=[
                    ChatMessage(
                        role=message["role"],
                        content=message["content"],
                    )
                    for message in data["messages"]
                ],
                approved=data["approved"],
            )

        def specification(data: dict) -> Specification:
            return Specification(
                id=data["id"],
                name=data["name"],
                children=[component(child) for child in data["children"]],
            )

        try:
            completed = False

            async for message in self._add_component_client.execute(
                self._specification_id,
                parent_component_id,
                component_id,
                component_type,
                name,
            ):
                match MessageTypes(message["type"]):
                    case MessageTypes.ERROR:
                        yield ComponentAdditionFailed(message["error"])
                        return

                    case MessageTypes.EVENT:
                        yield ComponentAdding(message["content"])

                    case MessageTypes.RESPONSE:
                        added_component = component(message["component"])

                        if added_component.id != component_id:
                            yield ComponentAdditionFailed(
                                f"Unexpected component: {added_component.id}",
                            )
                            return

                        added_specification = specification(
                            message["specification"],
                        )

                        yield ComponentAdded(
                            added_component,
                            added_specification,
                        )
                        completed = True
                        return

            if not completed:
                yield ComponentAdditionFailed(
                    "Add component completed without a response.",
                )

        except Exception as error:
            yield ComponentAdditionFailed(str(error))

    async def delete_component(
        self,
        component_id: str,
    ) -> AsyncIterator[ComponentDeleting | ComponentDeleted | ComponentDeletionFailed]:
        def component(data: dict) -> Component:
            return Component(
                id=data["id"],
                type=ComponentTypes(data["type"]),
                name=data["name"],
                definition_path=data["definition_path"],
                value=data["value"],
                children=[component(child) for child in data["children"]],
                messages=[
                    ChatMessage(
                        role=message["role"],
                        content=message["content"],
                    )
                    for message in data["messages"]
                ],
                approved=data["approved"],
            )

        def specification(data: dict) -> Specification:
            return Specification(
                id=data["id"],
                name=data["name"],
                children=[component(child) for child in data["children"]],
            )

        try:
            completed = False

            async for message in self._delete_component_client.execute(
                self._specification_id,
                component_id,
            ):
                match MessageTypes(message["type"]):
                    case MessageTypes.ERROR:
                        yield ComponentDeletionFailed(message["error"])
                        return

                    case MessageTypes.EVENT:
                        yield ComponentDeleting(message["content"])

                    case MessageTypes.RESPONSE:
                        deleted_specification = specification(
                            message["specification"],
                        )

                        yield ComponentDeleted(
                            component_id,
                            deleted_specification,
                        )
                        completed = True
                        return

            if not completed:
                yield ComponentDeletionFailed(
                    "Delete component completed without a response.",
                )

        except Exception as error:
            yield ComponentDeletionFailed(str(error))

    async def update_component(
        self,
        component_id: str,
        value: dict[str, Any],
    ) -> AsyncIterator[ComponentUpdating | ComponentUpdated | ComponentUpdateFailed]:
        def component(data: dict) -> Component:
            return Component(
                id=data["id"],
                type=ComponentTypes(data["type"]),
                name=data["name"],
                definition_path=data["definition_path"],
                value=data["value"],
                children=[component(child) for child in data["children"]],
                messages=[
                    ChatMessage(
                        role=message["role"],
                        content=message["content"],
                    )
                    for message in data["messages"]
                ],
                approved=data["approved"],
            )

        def specification(data: dict) -> Specification:
            return Specification(
                id=data["id"],
                name=data["name"],
                children=[component(child) for child in data["children"]],
            )

        try:
            completed = False

            async for message in self._update_component_client.execute(
                self._specification_id,
                component_id,
                value,
            ):
                match MessageTypes(message["type"]):
                    case MessageTypes.ERROR:
                        yield ComponentUpdateFailed(message["error"])
                        return

                    case MessageTypes.EVENT:
                        yield ComponentUpdating(message["content"])

                    case MessageTypes.RESPONSE:
                        updated_component = component(message["component"])

                        if updated_component.id != component_id:
                            yield ComponentUpdateFailed(
                                f"Unexpected component: {updated_component.id}",
                            )
                            return

                        updated_specification = specification(
                            message["specification"],
                        )

                        yield ComponentUpdated(
                            updated_component,
                            updated_specification,
                        )
                        completed = True
                        return

            if not completed:
                yield ComponentUpdateFailed(
                    "Update component completed without a response.",
                )

        except Exception as error:
            yield ComponentUpdateFailed(str(error))

    async def approve_component(
        self,
        component_id: str,
    ) -> AsyncIterator[ComponentApproving | ComponentApproved | ComponentApprovalFailed]:
        def component(data: dict) -> Component:
            return Component(
                id=data["id"],
                type=ComponentTypes(data["type"]),
                name=data["name"],
                definition_path=data["definition_path"],
                value=data["value"],
                children=[component(child) for child in data["children"]],
                messages=[
                    ChatMessage(
                        role=message["role"],
                        content=message["content"],
                    )
                    for message in data["messages"]
                ],
                approved=data["approved"],
            )

        def specification(data: dict) -> Specification:
            return Specification(
                id=data["id"],
                name=data["name"],
                children=[component(child) for child in data["children"]],
            )

        try:
            completed = False

            async for message in self._approve_component_client.execute(
                self._specification_id,
                component_id,
            ):
                match MessageTypes(message["type"]):
                    case MessageTypes.ERROR:
                        yield ComponentApprovalFailed(message["error"])
                        return

                    case MessageTypes.EVENT:
                        yield ComponentApproving(message["content"])

                    case MessageTypes.RESPONSE:
                        approved_component = component(message["component"])

                        if approved_component.id != component_id:
                            yield ComponentApprovalFailed(
                                f"Unexpected component: {approved_component.id}",
                            )
                            return

                        approved_specification = specification(
                            message["specification"],
                        )

                        yield ComponentApproved(
                            approved_component,
                            approved_specification,
                        )
                        completed = True
                        return

            if not completed:
                yield ComponentApprovalFailed(
                    "Approve component completed without a response.",
                )

        except Exception as error:
            yield ComponentApprovalFailed(str(error))

    async def send_message(
        self,
        component_id: str,
        content: str,
    ) -> AsyncIterator[ChatContentReceived | ChatMessageReceived | ChatComponentUpdated | ChatMessageFailed]:
        def component(data: dict) -> Component:
            return Component(
                id=data["id"],
                type=ComponentTypes(data["type"]),
                name=data["name"],
                definition_path=data["definition_path"],
                value=data["value"],
                children=[component(child) for child in data["children"]],
                messages=[
                    ChatMessage(
                        role=message["role"],
                        content=message["content"],
                    )
                    for message in data["messages"]
                ],
                approved=data["approved"],
            )

        def specification(data: dict) -> Specification:
            return Specification(
                id=data["id"],
                name=data["name"],
                children=[component(child) for child in data["children"]],
            )

        try:
            completed = False

            async for message in self._send_message_client.execute(
                self._specification_id,
                component_id,
                content,
            ):
                match MessageTypes(message["type"]):
                    case MessageTypes.ERROR:
                        yield ChatMessageFailed(message["error"])
                        return

                    case MessageTypes.EVENT:
                        yield ChatContentReceived(message["content"])

                    case MessageTypes.RESPONSE:
                        updated_component = component(message["component"])

                        if updated_component.id != component_id:
                            yield ChatMessageFailed(
                                f"Unexpected component: {updated_component.id}",
                            )
                            return

                        for chat_message in updated_component.messages:
                            if chat_message.role == "assistant":
                                yield ChatMessageReceived(chat_message)

                        updated_specification = specification(
                            message["specification"],
                        )

                        yield ChatComponentUpdated(
                            updated_component,
                            updated_specification,
                        )
                        completed = True
                        return

            if not completed:
                yield ChatMessageFailed(
                    "Send message completed without a response.",
                )

        except Exception as error:
            yield ChatMessageFailed(str(error))

    async def preview(
        self,
    ) -> AsyncIterator[PreviewGenerating | PreviewGenerated | PreviewGenerationFailed]:
        try:
            completed = False

            async for message in self._preview_client.execute(
                self._specification_id,
            ):
                match MessageTypes(message["type"]):
                    case MessageTypes.ERROR:
                        yield PreviewGenerationFailed(message["error"])
                        return

                    case MessageTypes.EVENT:
                        yield PreviewGenerating(message["content"])

                    case MessageTypes.RESPONSE:
                        markdown = message["markdown"]

                        if not isinstance(markdown, str) or not markdown.strip():
                            yield PreviewGenerationFailed(
                                "Invalid markdown in response.",
                            )
                            return

                        yield PreviewGenerated(
                            Preview(markdown=markdown),
                        )
                        completed = True
                        return

            if not completed:
                yield PreviewGenerationFailed(
                    "Preview completed without a response.",
                )

        except Exception as error:
            yield PreviewGenerationFailed(str(error))

    async def save(
        self,
    ) -> AsyncIterator[Saving | Saved | SaveFailed]:
        try:
            completed = False

            async for message in self._save_client.execute(
                self._specification_id,
            ):
                match MessageTypes(message["type"]):
                    case MessageTypes.ERROR:
                        yield SaveFailed(message["error"])
                        return

                    case MessageTypes.EVENT:
                        yield Saving(message["content"])

                    case MessageTypes.RESPONSE:
                        yield Saved(self._specification_id)
                        completed = True
                        return

            if not completed:
                yield SaveFailed(
                    "Save completed without a response.",
                )

        except Exception as error:
            yield SaveFailed(str(error))
