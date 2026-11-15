from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any, Protocol

from textual import on
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.message import Message
from textual.screen import ModalScreen
from textual.theme import Theme
from textual.widgets import (
    Button,
    Footer,
    Header,
    Input,
    Label,
    Markdown,
    RichLog,
    Select,
    Static,
    TextArea,
    Tree,
)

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
    PreviewGenerated,
    PreviewGenerating,
    PreviewGenerationFailed,
    Saved,
    SaveFailed,
    Saving,
    Specification,
)
from tui.css import CSS

ONE_MONOKAI = Theme(
    name="one-monokai",
    primary="#A9D9DF",
    secondary="#C5DDA0",
    accent="#C9A9E8",
    foreground="#F5F3E8",
    background="#282923",
    surface="#303128",
    panel="#24251F",
    success="#C5DDA0",
    warning="#E9DFA6",
    error="#E9A1B3",
    dark=True,
)


class Configurator(Protocol):
    def get_definition(
        self,
        definition_path: str,
    ) -> dict[str, Any]: ...

    def get_children(
        self,
        definition_path: str,
    ) -> dict[str, dict[str, Any]]: ...


class Constructor(Protocol):
    async def load(
        self,
    ) -> AsyncIterator[Loading | Loaded | LoadFailed]: ...

    async def get_component(
        self,
        component_id: str,
    ) -> AsyncIterator[ComponentSelecting | ComponentSelected | ComponentSelectionFailed]: ...

    async def get_parent_component_id(
        self,
        component_id: str,
    ) -> str | None: ...

    async def add_component(
        self,
        parent_component_id: str,
        component_id: str,
        component_type: ComponentTypes,
        name: str,
    ) -> AsyncIterator[ComponentAdding | ComponentAdded | ComponentAdditionFailed]: ...

    async def delete_component(
        self,
        component_id: str,
    ) -> AsyncIterator[ComponentDeleting | ComponentDeleted | ComponentDeletionFailed]: ...

    async def approve_component(
        self,
        component_id: str,
    ) -> AsyncIterator[ComponentApproving | ComponentApproved | ComponentApprovalFailed]: ...

    async def update_component(
        self,
        component_id: str,
        value: dict[str, Any],
    ) -> AsyncIterator[ComponentUpdating | ComponentUpdated | ComponentUpdateFailed]: ...

    async def send_message(
        self,
        component_id: str,
        content: str,
    ) -> AsyncIterator[ChatContentReceived | ChatMessageReceived | ChatComponentUpdated | ChatMessageFailed]: ...

    async def preview(
        self,
    ) -> AsyncIterator[PreviewGenerating | PreviewGenerated | PreviewGenerationFailed]: ...

    async def save(
        self,
    ) -> AsyncIterator[Saving | Saved | SaveFailed]: ...


class ComponentSelectedMessage(Message):
    def __init__(self, component_id: str) -> None:
        super().__init__()
        self.component_id = component_id


class ComponentOpenRequested(Message):
    def __init__(self, component_id: str) -> None:
        super().__init__()
        self.component_id = component_id


class BackRequested(Message):
    pass


class AddRequested(Message):
    def __init__(self, parent_id: str) -> None:
        super().__init__()
        self.parent_id = parent_id


class DeleteRequested(Message):
    def __init__(self, component_id: str) -> None:
        super().__init__()
        self.component_id = component_id


class ApproveRequested(Message):
    def __init__(self, component_id: str) -> None:
        super().__init__()
        self.component_id = component_id


class ApplyRequested(Message):
    def __init__(
        self,
        component_id: str,
        values: dict[str, dict[str, Any]],
    ) -> None:
        super().__init__()
        self.component_id = component_id
        self.values = values


class OpenAssistantRequested(Message):
    def __init__(self, component_id: str) -> None:
        super().__init__()
        self.component_id = component_id


class ChatRequested(Message):
    def __init__(
        self,
        component_id: str,
        content: str,
    ) -> None:
        super().__init__()
        self.component_id = component_id
        self.content = content


class Explorer(Tree):
    def __init__(self, **kwargs: Any) -> None:
        super().__init__("Specification", **kwargs)

    def show_specification(
        self,
        specification: Specification,
    ) -> None:
        self.clear()
        self.root.set_label(specification.name)
        self.root.data = None

        stack = [(self.root, component) for component in reversed(specification.children)]

        while stack:
            parent_node, component = stack.pop()

            node = parent_node.add(
                component.name,
                data=component.id,
                expand=False,
            )

            for child in reversed(component.children):
                stack.append((node, child))

        self.root.expand()

    @on(Tree.NodeSelected)
    def on_node_selected(
        self,
        event: Tree.NodeSelected,
    ) -> None:
        match event.node.data:
            case str() as component_id:
                self.post_message(
                    ComponentSelectedMessage(component_id),
                )

            case _:
                return


class ComponentButton(Button):
    def __init__(
        self,
        component_id: str,
        label: str,
    ) -> None:
        super().__init__(
            label,
            classes="component-button",
            variant="default",
        )
        self.component_id = component_id


class FieldInput(Input):
    def __init__(
        self,
        component_id: str,
        value: str,
        **kwargs: Any,
    ) -> None:
        super().__init__(
            value=value,
            **kwargs,
        )
        self.component_id = component_id


class FieldTextArea(TextArea):
    def __init__(
        self,
        component_id: str,
        value: str,
        **kwargs: Any,
    ) -> None:
        super().__init__(
            value,
            **kwargs,
        )
        self.component_id = component_id


class FieldSelect(Select):
    def __init__(
        self,
        component_id: str,
        options: list[tuple[str, str]],
        value: str | Select.NULL,
        **kwargs: Any,
    ) -> None:
        super().__init__(
            options,
            value=value,
            **kwargs,
        )
        self.component_id = component_id


class Workspace(Vertical):
    def __init__(
        self,
        configurator: Configurator,
        **kwargs: Any,
    ) -> None:
        super().__init__(**kwargs)
        self.configurator = configurator
        self.component_id: str | None = None
        self.field_widgets: dict[
            str,
            Input | TextArea | Select,
        ] = {}

    def compose(self) -> ComposeResult:
        yield Static(
            "Select a component from Explorer.",
            classes="workspace-placeholder",
        )

    async def show_component(
        self,
        component: Component,
        parent_component_id: str | None,
    ) -> None:
        self.component_id = component.id
        self.field_widgets.clear()

        await self.remove_children()

        heading = [
            Static(
                component.name,
                classes="component-heading",
            ),
        ]

        if parent_component_id is not None:
            heading.append(
                Button(
                    "Back",
                    name="back",
                    variant="default",
                    classes="back-button",
                ),
            )

        await self.mount(
            Horizontal(
                *heading,
                classes="workspace-heading",
            ),
        )

        fields = (
            [component]
            if component.type == ComponentTypes.FIELD
            else [child for child in component.children if child.type == ComponentTypes.FIELD]
        )

        children = [child for child in component.children if child.type == ComponentTypes.COMPONENT]

        for field_component in fields:
            definition = self.configurator.get_definition(
                field_component.definition_path,
            )

            label = definition.get(
                "label",
                field_component.name,
            )
            value = str(
                field_component.value.get("value", ""),
            )
            widget_type = definition.get(
                "widget",
                "input",
            )
            editable = definition.get(
                "editable",
                True,
            )

            await self.mount(
                Label(
                    str(label),
                    classes="field-label",
                ),
            )

            match widget_type:
                case "text_area" | "code_editor":
                    widget: Input | TextArea | Select = FieldTextArea(
                        field_component.id,
                        value,
                        read_only=not editable,
                        language=(definition.get("language") if widget_type == "code_editor" else None),
                        classes="field-input",
                    )

                case "select":
                    options = [(str(option), str(option)) for option in definition.get("options", [])]

                    widget = FieldSelect(
                        field_component.id,
                        options,
                        value if value else Select.NULL,
                        disabled=not editable,
                        classes="field-input",
                    )

                case _:
                    widget = FieldInput(
                        field_component.id,
                        value,
                        disabled=not editable,
                        classes="field-input",
                    )

            self.field_widgets[field_component.id] = widget

            await self.mount(widget)

            await self.mount(
                Button(
                    "Assistant",
                    classes="assistant-button",
                    name=f"assistant:{field_component.id}",
                    variant="primary",
                ),
            )

        if component.type != ComponentTypes.FIELD:
            if children:
                await self.mount(
                    Static(
                        "COMPONENTS",
                        classes="section-label",
                    ),
                )

                for child in children:
                    await self.mount(
                        ComponentButton(
                            child.id,
                            child.name,
                        ),
                    )

                await self.mount(
                    Button(
                        "Add component",
                        name=f"add:{component.id}",
                        variant="primary",
                    ),
                )

            if not fields and not children:
                await self.mount(
                    Static(
                        "This component has no fields or children.",
                        classes="workspace-placeholder",
                    ),
                )

        await self.mount(
            Horizontal(
                Button(
                    "Apply changes",
                    id="apply-changes",
                    variant="primary",
                ),
                Button(
                    "Approve",
                    name=f"approve:{component.id}",
                    variant="success",
                ),
                Button(
                    "Delete",
                    name=f"delete:{component.id}",
                    variant="error",
                ),
                classes="workspace-actions",
            ),
        )

    async def clear_selection(self) -> None:
        self.component_id = None
        self.field_widgets.clear()

        await self.remove_children()

        await self.mount(
            Static(
                "Select a component from Explorer.",
                classes="workspace-placeholder",
            ),
        )

    @on(Button.Pressed)
    def on_button_pressed(
        self,
        event: Button.Pressed,
    ) -> None:
        button = event.button

        match button:
            case ComponentButton():
                self.post_message(
                    ComponentOpenRequested(
                        button.component_id,
                    ),
                )
                return

            case _:
                pass

        if button.name == "back":
            self.post_message(BackRequested())
            return

        if button.id == "apply-changes":
            if self.component_id is None:
                return

            values: dict[str, dict[str, Any]] = {}

            for component_id, widget in self.field_widgets.items():
                match widget:
                    case Input():
                        value = widget.value

                    case TextArea():
                        value = widget.text

                    case Select():
                        value = "" if widget.value is Select.NULL else str(widget.value)

                    case _:
                        continue

                values[component_id] = {
                    "value": value,
                }

            self.post_message(
                ApplyRequested(
                    self.component_id,
                    values,
                ),
            )
            return

        if button.name is None:
            return

        action, separator, component_id = button.name.partition(":")

        if not separator:
            return

        match action:
            case "add":
                self.post_message(
                    AddRequested(component_id),
                )

            case "delete":
                self.post_message(
                    DeleteRequested(component_id),
                )

            case "approve":
                self.post_message(
                    ApproveRequested(component_id),
                )

            case "assistant":
                self.post_message(
                    OpenAssistantRequested(component_id),
                )


class Assistant(ModalScreen[None]):
    def __init__(
        self,
        component: Component,
    ) -> None:
        super().__init__()

        self.component_id = component.id
        self.component_name = component.name
        self.current_value = str(
            component.value.get("value", ""),
        )
        self.messages = list(component.messages)

    def compose(self) -> ComposeResult:
        with Vertical(id="chat-dialog"):
            yield Static(
                f"ASSISTANT / {self.component_name}",
                id="chat-title",
            )

            yield Label("CURRENT VALUE")

            yield TextArea(
                self.current_value,
                read_only=True,
                id="chat-current-value",
            )

            yield Label("CONVERSATION")

            yield RichLog(
                id="chat-history",
                wrap=True,
                markup=False,
                highlight=False,
                auto_scroll=True,
            )

            with Horizontal(id="chat-input-row"):
                yield Input(
                    placeholder="Message the assistant...",
                    id="chat-input",
                )

                yield Button(
                    "Send",
                    id="chat-send",
                    variant="primary",
                )

            with Horizontal(id="chat-action-row"):
                yield Button(
                    "Approve",
                    id="chat-approve",
                    variant="success",
                )

                yield Button(
                    "Close",
                    id="chat-close",
                    variant="error",
                )

    async def on_mount(self) -> None:
        log = self.query_one(
            "#chat-history",
            RichLog,
        )

        for message in self.messages:
            log.write(
                f"{message.role.upper()}\n{message.content}\n",
            )

        self.query_one(
            "#chat-input",
            Input,
        ).focus()

    @on(Button.Pressed, "#chat-send")
    @on(Input.Submitted, "#chat-input")
    def on_send_message(
        self,
        event: Button.Pressed | Input.Submitted,
    ) -> None:
        input_widget = self.query_one(
            "#chat-input",
            Input,
        )
        content = input_widget.value.strip()

        if not content:
            return

        input_widget.value = ""

        self.messages.append(
            ChatMessage(
                role="user",
                content=content,
            ),
        )

        self.query_one(
            "#chat-history",
            RichLog,
        ).write(
            f"USER\n{content}\n",
        )

        self.post_message(
            ChatRequested(
                self.component_id,
                content,
            ),
        )

    @on(Button.Pressed, "#chat-approve")
    def on_approve_pressed(
        self,
        event: Button.Pressed,
    ) -> None:
        self.dismiss()

    @on(Button.Pressed, "#chat-close")
    def on_close_pressed(
        self,
        event: Button.Pressed,
    ) -> None:
        self.dismiss()


class AddComponentDialog(
    ModalScreen[tuple[str, ComponentTypes, str] | None],
):
    def __init__(
        self,
        child_definitions: dict[str, dict[str, Any]],
        existing_names: set[str],
    ) -> None:
        super().__init__()

        self.child_definitions = child_definitions
        self.existing_names = existing_names

    def compose(self) -> ComposeResult:
        options = [
            (name, name)
            for name, definition in self.child_definitions.items()
            if (definition.get("multiple", False) or name not in self.existing_names)
        ]

        with Vertical(id="add-component-dialog"):
            yield Static(
                "ADD COMPONENT",
                classes="dialog-title",
            )

            yield Select(
                options,
                prompt="Choose component type",
                id="component-type",
            )

            yield Label("Component ID")

            yield Input(
                placeholder="Enter component ID",
                id="component-id",
            )

            with Horizontal(classes="dialog-actions"):
                yield Button(
                    "Add",
                    id="confirm-add",
                    variant="success",
                )

                yield Button(
                    "Cancel",
                    id="cancel-add",
                    variant="error",
                )

    @on(Button.Pressed, "#confirm-add")
    def on_confirm_add(
        self,
        event: Button.Pressed,
    ) -> None:
        selected = self.query_one(
            "#component-type",
            Select,
        ).value

        component_id = self.query_one(
            "#component-id",
            Input,
        ).value.strip()

        if selected is Select.NULL or not component_id:
            return

        name = str(selected)
        definition = self.child_definitions[name]

        self.dismiss(
            (
                component_id,
                ComponentTypes(definition["type"]),
                name,
            ),
        )

    @on(Button.Pressed, "#cancel-add")
    def on_cancel_add(
        self,
        event: Button.Pressed,
    ) -> None:
        self.dismiss(None)


class ConfirmDialog(ModalScreen[bool]):
    def __init__(
        self,
        title: str,
        description: str,
    ) -> None:
        super().__init__()

        self.title = title
        self.description = description

    def compose(self) -> ComposeResult:
        with Vertical(id="confirm-dialog"):
            yield Static(
                self.title,
                classes="dialog-title",
            )

            yield Static(self.description)

            with Horizontal(classes="dialog-actions"):
                yield Button(
                    "Confirm",
                    id="confirm",
                    variant="error",
                )

                yield Button(
                    "Cancel",
                    id="cancel",
                    variant="primary",
                )

    @on(Button.Pressed, "#confirm")
    def on_confirm(
        self,
        event: Button.Pressed,
    ) -> None:
        self.dismiss(True)

    @on(Button.Pressed, "#cancel")
    def on_cancel(
        self,
        event: Button.Pressed,
    ) -> None:
        self.dismiss(False)


class PreviewDialog(ModalScreen[None]):
    def __init__(
        self,
        markdown: str,
    ) -> None:
        super().__init__()
        self.markdown = markdown

    def compose(self) -> ComposeResult:
        with Vertical(id="preview-dialog"):
            yield Static(
                "SPECIFICATION PREVIEW",
                classes="dialog-title",
            )

            yield Markdown(
                self.markdown,
                id="preview-content",
            )

            yield Button(
                "Close",
                id="close-preview",
                variant="primary",
            )

    @on(Button.Pressed, "#close-preview")
    def on_close(
        self,
        event: Button.Pressed,
    ) -> None:
        self.dismiss()


class BuilderApp(App):
    TITLE = "SDDMA"
    SUB_TITLE = "Specification Constructor"

    CSS = CSS

    BINDINGS = [
        Binding(
            "ctrl+s",
            "save",
            "Save",
            priority=True,
        ),
        Binding(
            "ctrl+p",
            "preview",
            "Preview",
            priority=True,
        ),
        Binding(
            "ctrl+r",
            "reload",
            "Reload",
            priority=True,
        ),
        Binding(
            "ctrl+l",
            "toggle_logs",
            "Logs",
            priority=True,
        ),
        Binding(
            "ctrl+q",
            "quit",
            "Quit",
            priority=True,
        ),
    ]

    def __init__(
        self,
        configurator: Configurator,
        constructor: Constructor,
    ) -> None:
        super().__init__()

        self.configurator = configurator
        self.constructor = constructor

    def compose(self) -> ComposeResult:
        yield Header()

        with Horizontal(id="main-content"):
            with Vertical(id="tree-panel"):
                yield Static(
                    "EXPLORER",
                    classes="panel-heading",
                )

                yield Explorer(
                    id="component-tree",
                )

            with Vertical(id="workspace-panel"):
                yield Static(
                    "WORKSPACE",
                    classes="panel-heading",
                )

                yield Workspace(
                    self.configurator,
                    id="workspace",
                )

        with Vertical(id="activity-panel"):
            yield Static(
                "OUTPUT",
                classes="panel-heading",
            )

            yield RichLog(
                id="logs",
                wrap=True,
                markup=False,
                highlight=False,
            )

        with Horizontal(id="status-bar"):
            yield Static(
                "SDDMA | READY",
                id="status",
            )

        yield Footer()

    @on(Button.Pressed)
    def on_button_pressed_feedback(
        self,
        event: Button.Pressed,
    ) -> None:
        button = event.button

        if button.disabled:
            return

        button.add_class("pressed")

        self.set_timer(
            0.16,
            lambda: button.remove_class("pressed"),
        )

    async def on_mount(self) -> None:
        self.register_theme(ONE_MONOKAI)
        self.theme = "one-monokai"

        self.query_one(
            "#activity-panel",
        ).display = False

        self.run_worker(
            self.on_reload(),
            group="load",
            exclusive=True,
        )

    def action_reload(self) -> None:
        self.run_worker(
            self.on_reload(),
            group="load",
            exclusive=True,
        )

    async def on_reload(self) -> None:
        try:
            specification = None

            async for event in self.constructor.load():
                match event:
                    case Loading():
                        self.query_one(
                            "#logs",
                            RichLog,
                        ).write(event.content)

                        self.query_one(
                            "#status",
                            Static,
                        ).update("SDDMA | LOADING")

                    case Loaded():
                        specification = event.specification

                    case LoadFailed():
                        raise RuntimeError(event.error)

            if specification is None:
                raise RuntimeError(
                    "Loading completed without a specification.",
                )

            self.query_one(
                Explorer,
            ).show_specification(specification)

            await self.query_one(
                Workspace,
            ).clear_selection()

            self.query_one(
                "#status",
                Static,
            ).update("SDDMA | READY")

        except Exception as error:
            message = f"ERROR: load: {error}"

            self.query_one(
                "#logs",
                RichLog,
            ).write(message)

            self.query_one(
                "#status",
                Static,
            ).update("SDDMA | LOAD FAILED")

            self.notify(
                f"Load failed: {error}",
                severity="error",
                timeout=8,
            )

    @on(ComponentSelectedMessage)
    def on_component_selected(
        self,
        event: ComponentSelectedMessage,
    ) -> None:
        self.run_worker(
            self.on_select(event.component_id),
            group="selection",
            exclusive=True,
        )

    @on(ComponentOpenRequested)
    def on_component_open_requested(
        self,
        event: ComponentOpenRequested,
    ) -> None:
        self.run_worker(
            self.on_select(event.component_id),
            group="selection",
            exclusive=True,
        )

    async def on_select(
        self,
        component_id: str,
    ) -> None:
        try:
            component = None

            async for event in self.constructor.get_component(
                component_id,
            ):
                match event:
                    case ComponentSelecting():
                        self.query_one(
                            "#logs",
                            RichLog,
                        ).write(event.content)

                    case ComponentSelected():
                        component = event.component

                    case ComponentSelectionFailed():
                        raise RuntimeError(event.error)

            if component is None:
                raise RuntimeError(
                    f"Component not found: {component_id}",
                )

            parent_id = await self.constructor.get_parent_component_id(
                component.id,
            )

            await self.query_one(
                Workspace,
            ).show_component(
                component,
                parent_component_id=parent_id,
            )

            self.query_one(
                "#status",
                Static,
            ).update(
                f"SDDMA | SELECTED: {component.name}",
            )

        except Exception as error:
            self.query_one(
                "#logs",
                RichLog,
            ).write(
                f"ERROR: select component: {error}",
            )

            self.query_one(
                "#status",
                Static,
            ).update("SDDMA | SELECT COMPONENT FAILED")

            self.notify(
                f"Select component failed: {error}",
                severity="error",
                timeout=8,
            )

    @on(BackRequested)
    def on_back_requested(
        self,
        event: BackRequested,
    ) -> None:
        self.run_worker(
            self.on_back(),
            group="selection",
            exclusive=True,
        )

    async def on_back(self) -> None:
        try:
            workspace = self.query_one(
                Workspace,
            )
            component_id = workspace.component_id

            if component_id is None:
                return

            parent_id = await self.constructor.get_parent_component_id(
                component_id,
            )

            if parent_id is None:
                return

            component = None

            async for event in self.constructor.get_component(
                parent_id,
            ):
                match event:
                    case ComponentSelecting():
                        self.query_one(
                            "#logs",
                            RichLog,
                        ).write(event.content)

                    case ComponentSelected():
                        component = event.component

                    case ComponentSelectionFailed():
                        raise RuntimeError(event.error)

            if component is None:
                raise RuntimeError(
                    f"Component not found: {parent_id}",
                )

            parent_component_id = await self.constructor.get_parent_component_id(
                component.id,
            )

            await workspace.show_component(
                component,
                parent_component_id=parent_component_id,
            )

            self.query_one(
                "#status",
                Static,
            ).update(
                f"SDDMA | SELECTED: {component.name}",
            )

        except Exception as error:
            self.query_one(
                "#logs",
                RichLog,
            ).write(
                f"ERROR: navigate back: {error}",
            )

            self.query_one(
                "#status",
                Static,
            ).update("SDDMA | NAVIGATE BACK FAILED")

            self.notify(
                f"Navigate back failed: {error}",
                severity="error",
                timeout=8,
            )

    @on(AddRequested)
    def on_add_requested(
        self,
        event: AddRequested,
    ) -> None:
        self.run_worker(
            self.on_add(event.parent_id),
            group="add",
            exclusive=True,
        )

    async def on_add(
        self,
        parent_id: str,
    ) -> None:
        try:
            parent = None

            async for event in self.constructor.get_component(
                parent_id,
            ):
                match event:
                    case ComponentSelecting():
                        self.query_one(
                            "#logs",
                            RichLog,
                        ).write(event.content)

                    case ComponentSelected():
                        parent = event.component

                    case ComponentSelectionFailed():
                        raise RuntimeError(event.error)

            if parent is None:
                raise RuntimeError(
                    f"Parent component not found: {parent_id}",
                )

            definitions = self.configurator.get_children(
                parent.definition_path,
            )

            result = await self.push_screen_wait(
                AddComponentDialog(
                    definitions,
                    {child.name for child in parent.children},
                ),
            )

            if result is None:
                return

            component_id, component_type, name = result
            added_component = None
            specification = None

            async for event in self.constructor.add_component(
                parent_id,
                component_id,
                component_type,
                name,
            ):
                match event:
                    case ComponentAdding():
                        self.query_one(
                            "#logs",
                            RichLog,
                        ).write(event.content)

                        self.query_one(
                            "#status",
                            Static,
                        ).update("SDDMA | ADDING COMPONENT")

                    case ComponentAdded():
                        specification = event.specification
                        added_component = event.component

                    case ComponentAdditionFailed():
                        raise RuntimeError(event.error)

            if specification is None or added_component is None:
                raise RuntimeError(
                    "Add completed without a result.",
                )

            self.query_one(
                Explorer,
            ).show_specification(specification)

            selected = None

            async for event in self.constructor.get_component(
                added_component.id,
            ):
                match event:
                    case ComponentSelecting():
                        self.query_one(
                            "#logs",
                            RichLog,
                        ).write(event.content)

                    case ComponentSelected():
                        selected = event.component

                    case ComponentSelectionFailed():
                        raise RuntimeError(event.error)

            if selected is None:
                raise RuntimeError(
                    f"Component not found: {added_component.id}",
                )

            selected_parent_id = await self.constructor.get_parent_component_id(
                selected.id,
            )

            await self.query_one(
                Workspace,
            ).show_component(
                selected,
                parent_component_id=selected_parent_id,
            )

            self.query_one(
                "#status",
                Static,
            ).update("SDDMA | COMPONENT ADDED")

        except Exception as error:
            self.query_one(
                "#logs",
                RichLog,
            ).write(
                f"ERROR: add component: {error}",
            )

            self.query_one(
                "#status",
                Static,
            ).update("SDDMA | ADD COMPONENT FAILED")

            self.notify(
                f"Add component failed: {error}",
                severity="error",
                timeout=8,
            )

    @on(DeleteRequested)
    def on_delete_requested(
        self,
        event: DeleteRequested,
    ) -> None:
        self.run_worker(
            self.on_delete(event.component_id),
            group="delete",
            exclusive=True,
        )

    async def on_delete(
        self,
        component_id: str,
    ) -> None:
        try:
            confirmed = await self.push_screen_wait(
                ConfirmDialog(
                    "DELETE COMPONENT",
                    f"Delete component {component_id}?",
                ),
            )

            if not confirmed:
                return

            specification = None

            async for event in self.constructor.delete_component(
                component_id,
            ):
                match event:
                    case ComponentDeleting():
                        self.query_one(
                            "#logs",
                            RichLog,
                        ).write(event.content)

                        self.query_one(
                            "#status",
                            Static,
                        ).update("SDDMA | DELETING COMPONENT")

                    case ComponentDeleted():
                        specification = event.specification

                    case ComponentDeletionFailed():
                        raise RuntimeError(event.error)

            if specification is None:
                raise RuntimeError(
                    "Delete completed without a specification.",
                )

            self.query_one(
                Explorer,
            ).show_specification(specification)

            workspace = self.query_one(
                Workspace,
            )
            selected_id = workspace.component_id

            if selected_id == component_id:
                await workspace.clear_selection()

            elif selected_id is not None:
                selected = None

                async for event in self.constructor.get_component(
                    selected_id,
                ):
                    match event:
                        case ComponentSelecting():
                            self.query_one(
                                "#logs",
                                RichLog,
                            ).write(event.content)

                        case ComponentSelected():
                            selected = event.component

                        case ComponentSelectionFailed():
                            selected = None

                if selected is None:
                    await workspace.clear_selection()
                else:
                    parent_id = await self.constructor.get_parent_component_id(
                        selected.id,
                    )

                    await workspace.show_component(
                        selected,
                        parent_component_id=parent_id,
                    )

            self.query_one(
                "#status",
                Static,
            ).update("SDDMA | COMPONENT DELETED")

        except Exception as error:
            self.query_one(
                "#logs",
                RichLog,
            ).write(
                f"ERROR: delete component: {error}",
            )

            self.query_one(
                "#status",
                Static,
            ).update("SDDMA | DELETE COMPONENT FAILED")

            self.notify(
                f"Delete component failed: {error}",
                severity="error",
                timeout=8,
            )

    @on(ApproveRequested)
    def on_approve_requested(
        self,
        event: ApproveRequested,
    ) -> None:
        self.run_worker(
            self.on_approve(event.component_id),
            group="approve",
            exclusive=False,
        )

    async def on_approve(
        self,
        component_id: str,
    ) -> None:
        try:
            specification = None

            async for event in self.constructor.approve_component(
                component_id,
            ):
                match event:
                    case ComponentApproving():
                        self.query_one(
                            "#logs",
                            RichLog,
                        ).write(event.content)

                        self.query_one(
                            "#status",
                            Static,
                        ).update("SDDMA | APPROVING")

                    case ComponentApproved():
                        specification = event.specification

                    case ComponentApprovalFailed():
                        raise RuntimeError(event.error)

            if specification is None:
                raise RuntimeError(
                    "Approve completed without a specification.",
                )

            self.query_one(
                Explorer,
            ).show_specification(specification)

            workspace = self.query_one(
                Workspace,
            )

            if workspace.component_id is not None:
                selected = None

                async for event in self.constructor.get_component(
                    workspace.component_id,
                ):
                    match event:
                        case ComponentSelecting():
                            self.query_one(
                                "#logs",
                                RichLog,
                            ).write(event.content)

                        case ComponentSelected():
                            selected = event.component

                        case ComponentSelectionFailed():
                            raise RuntimeError(event.error)

                if selected is not None:
                    parent_id = await self.constructor.get_parent_component_id(
                        selected.id,
                    )

                    await workspace.show_component(
                        selected,
                        parent_component_id=parent_id,
                    )

            self.query_one(
                "#status",
                Static,
            ).update("SDDMA | APPROVED")

        except Exception as error:
            self.query_one(
                "#logs",
                RichLog,
            ).write(
                f"ERROR: approve component: {error}",
            )

            self.query_one(
                "#status",
                Static,
            ).update("SDDMA | APPROVE FAILED")

            self.notify(
                f"Approve component failed: {error}",
                severity="error",
                timeout=8,
            )

    @on(ApplyRequested)
    def on_apply_requested(
        self,
        event: ApplyRequested,
    ) -> None:
        self.run_worker(
            self.on_apply(
                event.component_id,
                event.values,
            ),
            group="apply",
            exclusive=True,
        )

    async def on_apply(
        self,
        component_id: str,
        values: dict[str, dict[str, Any]],
    ) -> None:
        try:
            if not values:
                self.query_one(
                    "#status",
                    Static,
                ).update("SDDMA | NO CHANGES")
                return

            updated = False
            specification = None

            for field_id, value in values.items():
                async for event in self.constructor.update_component(
                    field_id,
                    value,
                ):
                    match event:
                        case ComponentUpdating():
                            continue

                        case ComponentUpdated():
                            specification = event.specification
                            updated = True

                        case ComponentUpdateFailed():
                            raise RuntimeError(event.error)

            if not updated or specification is None:
                self.query_one(
                    "#status",
                    Static,
                ).update("SDDMA | NO CHANGES")
                return

            self.query_one(
                Explorer,
            ).show_specification(specification)

            selected = None

            async for event in self.constructor.get_component(
                component_id,
            ):
                match event:
                    case ComponentSelecting():
                        self.query_one(
                            "#logs",
                            RichLog,
                        ).write(event.content)

                    case ComponentSelected():
                        selected = event.component

                    case ComponentSelectionFailed():
                        raise RuntimeError(event.error)

            if selected is None:
                raise RuntimeError(
                    f"Component not found: {component_id}",
                )

            parent_id = await self.constructor.get_parent_component_id(
                selected.id,
            )

            await self.query_one(
                Workspace,
            ).show_component(
                selected,
                parent_component_id=parent_id,
            )

            self.query_one(
                "#status",
                Static,
            ).update("SDDMA | CHANGES APPLIED")

        except Exception as error:
            self.query_one(
                "#logs",
                RichLog,
            ).write(
                f"ERROR: update component: {error}",
            )

            self.query_one(
                "#status",
                Static,
            ).update("SDDMA | UPDATE COMPONENT FAILED")

            self.notify(
                f"Update component failed: {error}",
                severity="error",
                timeout=8,
            )

    @on(OpenAssistantRequested)
    def on_open_assistant_requested(
        self,
        event: OpenAssistantRequested,
    ) -> None:
        self.run_worker(
            self.on_open_assistant(event.component_id),
            group="assistant",
            exclusive=True,
        )

    async def on_open_assistant(
        self,
        component_id: str,
    ) -> None:
        try:
            component = None

            async for event in self.constructor.get_component(
                component_id,
            ):
                match event:
                    case ComponentSelecting():
                        self.query_one(
                            "#logs",
                            RichLog,
                        ).write(event.content)

                    case ComponentSelected():
                        component = event.component

                    case ComponentSelectionFailed():
                        raise RuntimeError(event.error)

            if component is None:
                raise RuntimeError(
                    f"Component not found: {component_id}",
                )

            await self.push_screen(
                Assistant(component),
            )

        except Exception as error:
            self.query_one(
                "#logs",
                RichLog,
            ).write(
                f"ERROR: open assistant: {error}",
            )

            self.query_one(
                "#status",
                Static,
            ).update("SDDMA | OPEN ASSISTANT FAILED")

            self.notify(
                f"Open assistant failed: {error}",
                severity="error",
                timeout=8,
            )

    @on(ChatRequested)
    def on_chat_requested(
        self,
        event: ChatRequested,
    ) -> None:
        self.run_worker(
            self.on_send_message(
                event.component_id,
                event.content,
            ),
            group=f"chat-{event.component_id}",
            exclusive=False,
        )

    async def on_send_message(
        self,
        component_id: str,
        content: str,
    ) -> None:
        try:
            specification = None

            async for event in self.constructor.send_message(
                component_id,
                content,
            ):
                match event:
                    case ChatContentReceived():
                        self.query_one(
                            "#logs",
                            RichLog,
                        ).write(event.content)

                    case ChatMessageReceived():
                        match self.screen:
                            case Assistant() as assistant:
                                message = event.message

                                if message.role.lower() not in {
                                    "user",
                                    "you",
                                }:
                                    assistant.messages.append(message)

                                    assistant.query_one(
                                        "#chat-history",
                                        RichLog,
                                    ).write(
                                        f"{message.role.upper()}\n{message.content}\n",
                                    )

                            case _:
                                pass

                    case ChatComponentUpdated():
                        specification = event.specification

                    case ChatMessageFailed():
                        raise RuntimeError(event.error)

            if specification is not None:
                self.query_one(
                    Explorer,
                ).show_specification(specification)

                match self.screen:
                    case Assistant() as assistant:
                        refreshed = None

                        async for event in self.constructor.get_component(
                            component_id,
                        ):
                            match event:
                                case ComponentSelecting():
                                    self.query_one(
                                        "#logs",
                                        RichLog,
                                    ).write(event.content)

                                case ComponentSelected():
                                    refreshed = event.component

                                case ComponentSelectionFailed():
                                    raise RuntimeError(event.error)

                        if refreshed is not None:
                            assistant.current_value = str(
                                refreshed.value.get("value", ""),
                            )

                            assistant.query_one(
                                "#chat-current-value",
                                TextArea,
                            ).text = assistant.current_value

                    case _:
                        pass

                workspace = self.query_one(
                    Workspace,
                )

                if workspace.component_id == component_id:
                    selected = None

                    async for event in self.constructor.get_component(
                        component_id,
                    ):
                        match event:
                            case ComponentSelecting():
                                self.query_one(
                                    "#logs",
                                    RichLog,
                                ).write(event.content)

                            case ComponentSelected():
                                selected = event.component

                            case ComponentSelectionFailed():
                                raise RuntimeError(event.error)

                    if selected is not None:
                        parent_id = await self.constructor.get_parent_component_id(
                            selected.id,
                        )

                        await workspace.show_component(
                            selected,
                            parent_component_id=parent_id,
                        )

        except Exception as error:
            self.query_one(
                "#logs",
                RichLog,
            ).write(
                f"ERROR: assistant: {error}",
            )

            self.query_one(
                "#status",
                Static,
            ).update("SDDMA | ASSISTANT FAILED")

            self.notify(
                f"Assistant failed: {error}",
                severity="error",
                timeout=8,
            )

    def action_preview(self) -> None:
        self.run_worker(
            self.on_preview(),
            group="preview",
            exclusive=True,
        )

    async def on_preview(self) -> None:
        try:
            markdown = None

            async for event in self.constructor.preview():
                match event:
                    case PreviewGenerating():
                        self.query_one(
                            "#logs",
                            RichLog,
                        ).write(event.content)

                        self.query_one(
                            "#status",
                            Static,
                        ).update("SDDMA | GENERATING PREVIEW")

                    case PreviewGenerated():
                        markdown = event.preview.markdown

                    case PreviewGenerationFailed():
                        raise RuntimeError(event.error)

            if markdown is None:
                raise RuntimeError(
                    "Preview completed without a result.",
                )

            await self.push_screen(
                PreviewDialog(markdown),
            )

            self.query_one(
                "#status",
                Static,
            ).update("SDDMA | READY")

        except Exception as error:
            self.query_one(
                "#logs",
                RichLog,
            ).write(
                f"ERROR: preview: {error}",
            )

            self.query_one(
                "#status",
                Static,
            ).update("SDDMA | PREVIEW FAILED")

            self.notify(
                f"Preview failed: {error}",
                severity="error",
                timeout=8,
            )

    def action_save(self) -> None:
        self.run_worker(
            self.on_save(),
            group="save",
            exclusive=True,
        )

    async def on_save(self) -> None:
        try:
            saved = False

            async for event in self.constructor.save():
                match event:
                    case Saving():
                        self.query_one(
                            "#logs",
                            RichLog,
                        ).write(event.content)

                        self.query_one(
                            "#status",
                            Static,
                        ).update("SDDMA | SAVING")

                    case Saved():
                        saved = True

                        self.query_one(
                            "#logs",
                            RichLog,
                        ).write("Specification saved.")

                    case SaveFailed():
                        raise RuntimeError(event.error)

            if not saved:
                raise RuntimeError(
                    "Save completed without a Saved event.",
                )

            self.query_one(
                "#status",
                Static,
            ).update("SDDMA | SAVED")

        except Exception as error:
            self.query_one(
                "#logs",
                RichLog,
            ).write(
                f"ERROR: save: {error}",
            )

            self.query_one(
                "#status",
                Static,
            ).update("SDDMA | SAVE FAILED")

            self.notify(
                f"Save failed: {error}",
                severity="error",
                timeout=8,
            )

    def action_toggle_logs(self) -> None:
        panel = self.query_one(
            "#activity-panel",
        )

        panel.display = not panel.display

        self.query_one(
            "#status",
            Static,
        ).update(
            "SDDMA | OUTPUT" if panel.display else "SDDMA | READY",
        )
