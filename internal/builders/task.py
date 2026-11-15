from __future__ import annotations

from collections.abc import AsyncIterator, Awaitable, Callable
from typing import Any, Protocol

from textual import on
from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical
from textual.screen import Screen
from textual.widgets import (
    Button,
    Footer,
    Header,
    Input,
    RichLog,
    Static,
    TextArea,
    Tree,
)


class SpecificationGetStateClient(Protocol):
    def execute(self, specification_id: str) -> AsyncIterator[dict]: ...


class SpecificationGetNodeClient(Protocol):
    def execute(
        self,
        specification_id: str,
        node_id: str,
    ) -> AsyncIterator[dict]: ...


class SpecificationSelectNodeClient(Protocol):
    def execute(
        self,
        specification_id: str,
        node_id: str,
    ) -> AsyncIterator[dict]: ...


class SpecificationAddNodeClient(Protocol):
    def execute(
        self,
        specification_id: str,
        parent_id: str,
        component_type: str,
        name: str,
    ) -> AsyncIterator[dict]: ...


class SpecificationDeleteNodeClient(Protocol):
    def execute(
        self,
        specification_id: str,
        node_id: str,
    ) -> AsyncIterator[dict]: ...


class SpecificationUpdateLeafClient(Protocol):
    def execute(
        self,
        specification_id: str,
        node_id: str,
        value: Any,
    ) -> AsyncIterator[dict]: ...


class SpecificationApproveLeafClient(Protocol):
    def execute(
        self,
        specification_id: str,
        node_id: str,
    ) -> AsyncIterator[dict]: ...


class SpecificationSendMessageClient(Protocol):
    def execute(
        self,
        specification_id: str,
        node_id: str,
        message: str,
    ) -> AsyncIterator[dict]: ...


class SpecificationPreviewClient(Protocol):
    def execute(self, specification_id: str) -> AsyncIterator[dict]: ...


class SpecificationSaveClient(Protocol):
    def execute(self, specification_id: str) -> AsyncIterator[dict]: ...


ONE_MONOKAI_CSS = """
Screen {
    background: #282c34;
    color: #abb2bf;
}

Header {
    height: 1;
    background: #21252b;
    color: #61afef;
    text-style: bold;
}

Footer {
    height: 1;
    background: #21252b;
    color: #5c6370;
}

Horizontal {
    width: 100%;
}

Vertical {
    width: 100%;
}

Static {
    color: #abb2bf;
}

#main-layout {
    height: 1fr;
    width: 100%;
    background: #282c34;
}

#specification-tree {
    width: 36;
    min-width: 28;
    height: 1fr;
    padding: 1;
    background: #21252b;
    border-right: solid #3e4451;
}

Tree {
    width: 100%;
    height: 1fr;
    padding: 0 1;
    background: #21252b;
    color: #abb2bf;
}

Tree:focus {
    background: #21252b;
}

Tree > .tree--guides {
    color: #5c6370;
}

Tree > .tree--guides-vertical {
    color: #3e4451;
}

Tree > .tree--guides-horizontal {
    color: #5c6370;
}

Tree > .tree--cursor {
    background: #353b45;
    color: #e5c07b;
    text-style: bold;
}

Tree:focus > .tree--cursor {
    background: #3e4451;
    color: #e5c07b;
    text-style: bold;
}

#workspace {
    width: 1fr;
    height: 1fr;
    padding: 1 2;
    background: #282c34;
}

.workspace-title {
    height: 3;
    width: 100%;
    margin-bottom: 1;
    padding: 0 1;
    content-align: left middle;
    background: #21252b;
    color: #e5c07b;
    text-style: bold;
    border-bottom: solid #3e4451;
}

.workspace-subtitle {
    height: 1;
    width: 100%;
    margin-bottom: 1;
    color: #61afef;
    text-style: bold;
}

.workspace-content {
    height: auto;
    width: 100%;
    padding: 1;
    color: #abb2bf;
}

.workspace-item {
    height: auto;
    min-height: 3;
    width: 100%;
    margin: 1 0;
    padding: 1 2;
    background: #21252b;
    color: #abb2bf;
    border: round #3e4451;
}

.workspace-item:hover {
    border: round #61afef;
}

.workspace-label {
    color: #c678dd;
    text-style: bold;
}

.status-approved {
    color: #98c379;
    text-style: bold;
}

.status-pending {
    color: #e5c07b;
    text-style: bold;
}

.status-error {
    color: #e06c75;
    text-style: bold;
}

#workspace-actions {
    height: auto;
    width: 100%;
    margin-top: 1;
}

Button {
    height: 3;
    min-width: 14;
    margin: 0 1 1 0;
    padding: 0 2;
    background: #353b45;
    color: #abb2bf;
    border: round #4b5263;
}

Button:hover {
    background: #3e4451;
    color: #ffffff;
    border: round #61afef;
}

Button:focus {
    background: #3e4451;
    color: #e5c07b;
    border: round #e5c07b;
    text-style: bold;
}

Button.-primary {
    background: #353b45;
    color: #61afef;
    border: round #61afef;
}

Button.-primary:hover {
    background: #3e4451;
    color: #ffffff;
}

Button.-success {
    background: #353b45;
    color: #98c379;
    border: round #98c379;
}

Button.-success:hover {
    background: #3e4451;
    color: #ffffff;
}

Button.-error {
    background: #353b45;
    color: #e06c75;
    border: round #e06c75;
}

Button.-error:hover {
    background: #3e4451;
    color: #ffffff;
}

Input {
    height: 3;
    padding: 0 1;
    background: #21252b;
    color: #abb2bf;
    border: round #3e4451;
}

Input:focus {
    background: #21252b;
    color: #ffffff;
    border: round #61afef;
}

Input > .input--placeholder {
    color: #5c6370;
}

TextArea {
    background: #21252b;
    color: #abb2bf;
    border: round #3e4451;
}

TextArea:focus {
    background: #21252b;
    color: #ffffff;
    border: round #61afef;
}

TextArea .text-area--cursor {
    color: #e5c07b;
}

TextArea .text-area--selection {
    background: #3e4451;
}

#output {
    height: 10;
    min-height: 5;
    width: 100%;
    padding: 0 1;
    background: #21252b;
    border-top: solid #3e4451;
}

#field-editor-layout {
    height: 1fr;
    width: 100%;
    background: #282c34;
}

#field-editor-panel {
    width: 1fr;
    height: 1fr;
    padding: 1 2;
    background: #282c34;
}

#field-chat-panel {
    width: 42%;
    min-width: 32;
    height: 1fr;
    padding: 1;
    background: #21252b;
    border-left: solid #3e4451;
}

#field-editor {
    height: 1fr;
    width: 100%;
    margin-bottom: 1;
}

#chat-history {
    height: 1fr;
    width: 100%;
    padding: 1;
    background: #21252b;
    color: #abb2bf;
    border: round #3e4451;
}

#message-input {
    width: 1fr;
    margin-top: 1;
}

#field-chat-panel Button {
    width: 100%;
    margin: 1 0;
}

#field-output {
    height: 6;
    min-height: 3;
    width: 100%;
    padding: 0 1;
    background: #21252b;
    border-top: solid #3e4451;
}

#field-editor-actions {
    height: auto;
    width: 100%;
    margin-top: 1;
}

RichLog {
    scrollbar-color: #5c6370;
    scrollbar-color-hover: #61afef;
    scrollbar-background: #21252b;
}

*:focus {
    text-style: none;
}

Button:focus {
    text-style: bold;
}
"""


class FieldEditorScreen(Screen[None]):
    CSS = ONE_MONOKAI_CSS

    BINDINGS = [
        ("ctrl+s", "save", "Save"),
        ("ctrl+enter", "approve", "Approve"),
        ("escape", "close", "Back"),
    ]

    def __init__(
        self,
        specification_id: str,
        field_id: str,
        field_name: str,
        field_value: Any,
        field_path: list[str],
        messages: list[dict],
        update_client: SpecificationUpdateLeafClient,
        approve_client: SpecificationApproveLeafClient,
        send_message_client: SpecificationSendMessageClient,
        on_saved: Callable[[], Awaitable[None]],
    ) -> None:
        super().__init__()

        self.specification_id = specification_id
        self.field_id = field_id
        self.field_name = field_name
        self.field_value = field_value
        self.field_path = field_path
        self.messages = messages

        self.update_client = update_client
        self.approve_client = approve_client
        self.send_message_client = send_message_client
        self.on_saved = on_saved

        self.field_editor: TextArea
        self.chat_history: RichLog
        self.message_input: Input
        self.output: RichLog

    def compose(self) -> ComposeResult:
        yield Header()

        with Horizontal(id="field-editor-layout"):
            with Vertical(id="field-editor-panel"):
                yield Static(
                    f"  {self.field_name}",
                    classes="workspace-title",
                )

                yield Static(
                    "  " + "  /  ".join(self.field_path),
                    classes="workspace-subtitle",
                )

                yield TextArea(
                    str(self.field_value or ""),
                    id="field-editor",
                )

                with Horizontal(id="field-editor-actions"):
                    yield Button(
                        "Save  [Ctrl+S]",
                        id="save-field",
                        classes="-primary",
                    )

                    yield Button(
                        "Approve  [Ctrl+Enter]",
                        id="approve-field",
                        classes="-success",
                    )

                    yield Button(
                        "Back",
                        id="back-field",
                    )

            with Vertical(id="field-chat-panel"):
                yield Static(
                    "  ✦  AI ASSISTANT",
                    classes="workspace-title",
                )

                yield RichLog(
                    id="chat-history",
                    wrap=True,
                    markup=True,
                )

                yield Input(
                    placeholder="Ask the assistant...",
                    id="message-input",
                )

                yield Button(
                    "Send message",
                    id="send-message",
                    classes="-primary",
                )

        yield RichLog(
            id="field-output",
            wrap=True,
            markup=True,
        )

        yield Footer()

    def on_mount(self) -> None:
        self.field_editor = self.query_one("#field-editor", TextArea)
        self.chat_history = self.query_one("#chat-history", RichLog)
        self.message_input = self.query_one("#message-input", Input)
        self.output = self.query_one("#field-output", RichLog)

        for message in self.messages:
            role = message.get("role", "")
            content = message.get("content", "")

            if role == "user":
                self.chat_history.write(
                    f"[bold #98c379]You[/bold #98c379]\n{content}\n",
                )
            else:
                self.chat_history.write(
                    f"[bold #61afef]Assistant[/bold #61afef]\n{content}\n",
                )

        self.field_editor.focus()

    @on(Button.Pressed, "#send-message")
    async def on_send_message(self) -> None:
        message = self.message_input.value.strip()

        if message:
            await self.send_message(message)

    @on(Input.Submitted, "#message-input")
    async def on_message_submitted(self) -> None:
        message = self.message_input.value.strip()

        if message:
            await self.send_message(message)

    async def send_message(self, message: str) -> None:
        self.chat_history.write(
            f"[bold #98c379]You[/bold #98c379]\n{message}\n",
        )

        self.message_input.value = ""

        try:
            async for event in self.send_message_client.execute(
                self.specification_id,
                self.field_id,
                message,
            ):
                if "error" in event:
                    self.output.write(
                        f"[bold #e06c75]Error:[/bold #e06c75] {event['error']}",
                    )
                    continue

                component = event.get("component")

                if isinstance(component, dict):
                    self.field_value = component.get("value", "")
                    self.field_editor.text = str(self.field_value)

                    self.messages = component.get("messages", [])
                    self.chat_history.clear()

                    for item in self.messages:
                        role = item.get("role", "")
                        content = item.get("content", "")

                        if role == "user":
                            self.chat_history.write(
                                f"[bold #98c379]You[/bold #98c379]\n{content}\n",
                            )
                        else:
                            self.chat_history.write(
                                f"[bold #61afef]Assistant[/bold #61afef]\n{content}\n",
                            )

        except Exception as exc:
            self.output.write(
                f"[bold #e06c75]Error:[/bold #e06c75] {exc}",
            )

    @on(Button.Pressed, "#save-field")
    async def on_save_field(self) -> None:
        await self.action_save()

    async def action_save(self) -> None:
        try:
            async for event in self.update_client.execute(
                self.specification_id,
                self.field_id,
                self.field_editor.text,
            ):
                if "error" in event:
                    self.output.write(
                        f"[bold #e06c75]Error:[/bold #e06c75] {event['error']}",
                    )
                    continue

                component = event.get("component")

                if isinstance(component, dict):
                    self.field_value = component.get("value", "")

                self.output.write(
                    "[bold #98c379]✓ Field saved[/bold #98c379]",
                )

            await self.on_saved()

        except Exception as exc:
            self.output.write(
                f"[bold #e06c75]Error:[/bold #e06c75] {exc}",
            )

    @on(Button.Pressed, "#approve-field")
    async def on_approve_field(self) -> None:
        await self.action_approve()

    async def action_approve(self) -> None:
        try:
            async for event in self.approve_client.execute(
                self.specification_id,
                self.field_id,
            ):
                if "error" in event:
                    self.output.write(
                        f"[bold #e06c75]Error:[/bold #e06c75] {event['error']}",
                    )
                    continue

                self.output.write(
                    "[bold #98c379]✓ Field approved[/bold #98c379]",
                )

            await self.on_saved()

        except Exception as exc:
            self.output.write(
                f"[bold #e06c75]Error:[/bold #e06c75] {exc}",
            )

    @on(Button.Pressed, "#back-field")
    def on_back(self) -> None:
        self.action_close()

    def action_close(self) -> None:
        self.app.pop_screen()


class TaskBuilder(App[None]):
    TITLE = "SDDMA"
    SUB_TITLE = "SPECIFICATION BUILDER  •  ONE MONOKAI"

    CSS = ONE_MONOKAI_CSS

    BINDINGS = [
        ("ctrl+s", "save", "Save"),
        ("ctrl+r", "refresh", "Refresh"),
        ("ctrl+p", "preview", "Preview"),
        ("ctrl+l", "logs", "Logs"),
        ("ctrl+q", "quit", "Quit"),
    ]

    ADDABLE_COMPONENTS = {
        "TaskSpecification": [
            ("Goal", "Goal"),
            ("Participants", "Participants"),
            ("Diagrams", "Diagrams"),
            ("Gherkins", "Gherkins"),
        ],
        "SpecificationContainer": [
            ("Goal", "Goal"),
            ("Participants", "Participants"),
            ("Diagrams", "Diagrams"),
            ("Gherkins", "Gherkins"),
        ],
        "Goal": [
            ("GoalItem", "Goal Item"),
        ],
        "GoalItem": [
            ("Version", "Version"),
        ],
        "Version": [
            ("GoalField", "Goal Field"),
        ],
        "Participants": [
            ("Participant", "Participant"),
        ],
        "Participant": [
            ("FQN", "FQN"),
            ("Role", "Role"),
            ("Interface", "Interface"),
        ],
        "Diagrams": [
            ("Diagram", "Diagram"),
        ],
        "Diagram": [
            ("Language", "Language"),
            ("Source", "Source"),
        ],
        "Gherkins": [
            ("Scenario", "Scenario"),
        ],
        "Scenario": [
            ("Scenario", "Scenario"),
            ("Given", "Given"),
            ("When", "When"),
            ("Then", "Then"),
        ],
    }

    def __init__(
        self,
        task_id: str,
        get_state_client: SpecificationGetStateClient,
        get_node_client: SpecificationGetNodeClient,
        select_node_client: SpecificationSelectNodeClient,
        add_node_client: SpecificationAddNodeClient,
        delete_node_client: SpecificationDeleteNodeClient,
        update_leaf_client: SpecificationUpdateLeafClient,
        approve_leaf_client: SpecificationApproveLeafClient,
        send_message_client: SpecificationSendMessageClient,
        preview_client: SpecificationPreviewClient,
        save_client: SpecificationSaveClient,
    ) -> None:
        super().__init__()

        self.task_id = task_id

        self.get_state_client = get_state_client
        self.get_node_client = get_node_client
        self.select_node_client = select_node_client
        self.add_node_client = add_node_client
        self.delete_node_client = delete_node_client
        self.update_leaf_client = update_leaf_client
        self.approve_leaf_client = approve_leaf_client
        self.send_message_client = send_message_client
        self.preview_client = preview_client
        self.save_client = save_client

        self.specification: dict[str, Any] = {}
        self.selected_node: dict[str, Any] | None = None

        self.tree: Tree
        self.workspace: Vertical
        self.output: RichLog

    def compose(self) -> ComposeResult:
        yield Header()

        with Horizontal(id="main-layout"):
            with Vertical(id="specification-tree"):
                yield Static(
                    "  ◈  SPECIFICATION",
                    classes="workspace-title",
                )

                yield Tree(
                    "Specification",
                    data={},
                    id="tree",
                )

            with Vertical(id="workspace"):
                yield Static(
                    "  WELCOME TO SPECIFICATION BUILDER",
                    classes="workspace-title",
                )

                yield Static(
                    "Select a component from the tree to begin.",
                    classes="workspace-content",
                )

        yield RichLog(
            id="output",
            wrap=True,
            markup=True,
        )

        yield Footer()

    def on_mount(self) -> None:
        self.tree = self.query_one("#tree", Tree)
        self.workspace = self.query_one("#workspace", Vertical)
        self.output = self.query_one("#output", RichLog)

        self.run_worker(
            self.load_specification(),
            name="load-specification",
            exclusive=True,
        )

    async def load_specification(self) -> None:
        try:
            specification = None

            async for message in self.get_state_client.execute(
                self.task_id,
            ):
                if "error" in message:
                    self.output.write(
                        f"[bold #e06c75]Error:[/bold #e06c75] {message['error']}",
                    )
                    continue

                specification = message.get("specification")

            if not isinstance(specification, dict):
                self.output.write(
                    "[bold #e06c75]Specification not found.[/bold #e06c75]",
                )
                return

            self.specification = specification
            self.selected_node = None

            self.tree.clear()
            self.tree.root.data = self.specification

            self.tree.root.set_label(
                f"[bold #e5c07b]{self.specification.get('name', self.task_id)}[/bold #e5c07b]",
            )

            nodes = [
                (self.tree.root, component)
                for component in reversed(
                    self.specification.get("children", []),
                )
            ]

            while nodes:
                parent, component = nodes.pop()

                component_type = component.get("type", "")
                component_name = component.get(
                    "name",
                    component_type or "Component",
                )

                if "children" in component:
                    label = f"[bold #61afef]▣ {component_name}[/bold #61afef]"
                elif component.get("approved", False):
                    label = f"[bold #98c379]◆ {component_name}[/bold #98c379]"
                else:
                    label = f"[#e5c07b]◇ {component_name}[/#e5c07b]"

                tree_node = parent.add(
                    label,
                    data=component,
                )

                for child in reversed(component.get("children", [])):
                    nodes.append((tree_node, child))

            self.tree.root.expand_all()

            await self.workspace.remove_children()

            await self.workspace.mount(
                Static(
                    "  ◈  TASK SPECIFICATION",
                    classes="workspace-title",
                ),
                Static(
                    f"  {self.specification.get('name', self.task_id)}",
                    classes="workspace-subtitle",
                ),
                Static(
                    "  Select a component in the navigation tree.",
                    classes="workspace-content",
                ),
            )

        except Exception as exc:
            self.output.write(
                f"[bold #e06c75]Error:[/bold #e06c75] {exc}",
            )

    @on(Tree.NodeSelected)
    async def on_tree_node_selected(
        self,
        event: Tree.NodeSelected,
    ) -> None:
        node_data = event.node.data

        if not isinstance(node_data, dict):
            return

        node_id = node_data.get("id")

        if not isinstance(node_id, str):
            return

        try:
            async for message in self.select_node_client.execute(
                self.task_id,
                node_id,
            ):
                if "error" in message:
                    self.output.write(
                        f"[bold #e06c75]Error:[/bold #e06c75] {message['error']}",
                    )

            node = None

            async for message in self.get_node_client.execute(
                self.task_id,
                node_id,
            ):
                if "error" in message:
                    self.output.write(
                        f"[bold #e06c75]Error:[/bold #e06c75] {message['error']}",
                    )
                    continue

                node = message.get("node")

            if not isinstance(node, dict):
                return

            self.selected_node = node

            if "children" not in node:
                self.push_screen(
                    FieldEditorScreen(
                        specification_id=self.task_id,
                        field_id=node_id,
                        field_name=str(
                            node.get("name", node.get("type", "Field")),
                        ),
                        field_value=node.get("value", ""),
                        field_path=[
                            str(node.get("type", "")),
                            str(node.get("name", "")),
                        ],
                        messages=node.get("messages", []),
                        update_client=self.update_leaf_client,
                        approve_client=self.approve_leaf_client,
                        send_message_client=self.send_message_client,
                        on_saved=self.load_specification,
                    ),
                )
                return

            await self.show_node(node)

        except Exception as exc:
            self.output.write(
                f"[bold #e06c75]Error:[/bold #e06c75] {exc}",
            )

    async def show_node(
        self,
        node: dict[str, Any],
    ) -> None:
        node_type = str(node.get("type", "Component"))
        title = str(node.get("name", node_type))
        children = node.get("children", [])

        widgets = [
            Static(
                f"  ◈  {title.upper()}",
                classes="workspace-title",
            ),
            Static(
                f"  COMPONENT TYPE  /  {node_type}",
                classes="workspace-subtitle",
            ),
            Static(
                f"  ID  /  {node.get('id', '')}",
                classes="workspace-item",
            ),
            Static(
                f"  CHILD COMPONENTS  /  {len(children)}",
                classes="workspace-item",
            ),
            Static(
                "  COMPONENTS",
                classes="workspace-title",
            ),
        ]

        if children:
            for child in children:
                child_name = child.get(
                    "name",
                    child.get("type", "Component"),
                )

                child_type = child.get("type", "")

                if "children" in child:
                    status = "[bold #61afef]CONTAINER[/bold #61afef]"
                elif child.get("approved", False):
                    status = "[bold #98c379]APPROVED[/bold #98c379]"
                else:
                    status = "[bold #e5c07b]PENDING[/bold #e5c07b]"

                widgets.append(
                    Static(
                        f"  {child_name}  ·  {child_type}  ·  {status}",
                        classes="workspace-item",
                    ),
                )
        else:
            widgets.append(
                Static(
                    "  No child components.",
                    classes="workspace-content",
                ),
            )

        widgets.append(
            Static(
                "  ACTIONS",
                classes="workspace-title",
            ),
        )

        if node_type in self.ADDABLE_COMPONENTS:
            for component_type, name in self.ADDABLE_COMPONENTS[node_type]:
                widgets.append(
                    Button(
                        f"+  Add {name}",
                        id=f"add:{component_type}:{name}",
                        classes="-primary",
                    ),
                )

        if node.get("id") != self.specification.get("id"):
            widgets.append(
                Button(
                    "✕  Delete component",
                    id="delete-node",
                    classes="-error",
                ),
            )

        await self.workspace.remove_children()
        await self.workspace.mount(*widgets)

    @on(Button.Pressed)
    async def on_workspace_action(
        self,
        event: Button.Pressed,
    ) -> None:
        if self.selected_node is None:
            return

        action = event.button.id

        if not isinstance(action, str):
            return

        if action.startswith("add:"):
            parts = action.split(":", 2)

            if len(parts) != 3:
                return

            component_type = parts[1]
            name = parts[2]

            parent_id = self.selected_node.get("id")

            if not isinstance(parent_id, str):
                return

            try:
                async for message in self.add_node_client.execute(
                    self.task_id,
                    parent_id,
                    component_type,
                    name,
                ):
                    if "error" in message:
                        self.output.write(
                            f"[bold #e06c75]Error:[/bold #e06c75] {message['error']}",
                        )

                await self.load_specification()

            except Exception as exc:
                self.output.write(
                    f"[bold #e06c75]Error:[/bold #e06c75] {exc}",
                )

        elif action == "delete-node":
            node_id = self.selected_node.get("id")

            if not isinstance(node_id, str):
                return

            if node_id == self.specification.get("id"):
                return

            try:
                async for message in self.delete_node_client.execute(
                    self.task_id,
                    node_id,
                ):
                    if "error" in message:
                        self.output.write(
                            f"[bold #e06c75]Error:[/bold #e06c75] {message['error']}",
                        )

                await self.load_specification()

            except Exception as exc:
                self.output.write(
                    f"[bold #e06c75]Error:[/bold #e06c75] {exc}",
                )

    async def action_refresh(self) -> None:
        await self.load_specification()

    async def action_save(self) -> None:
        try:
            async for message in self.save_client.execute(
                self.task_id,
            ):
                if "error" in message:
                    self.output.write(
                        f"[bold #e06c75]Error:[/bold #e06c75] {message['error']}",
                    )
                elif message.get("saved"):
                    self.output.write(
                        "[bold #98c379]✓ Specification saved[/bold #98c379]",
                    )

        except Exception as exc:
            self.output.write(
                f"[bold #e06c75]Error:[/bold #e06c75] {exc}",
            )

    async def action_preview(self) -> None:
        try:
            async for message in self.preview_client.execute(
                self.task_id,
            ):
                if "error" in message:
                    self.output.write(
                        f"[bold #e06c75]Error:[/bold #e06c75] {message['error']}",
                    )
                    continue

                markdown = message.get("markdown")

                if isinstance(markdown, str):
                    self.output.write(markdown)
                else:
                    self.output.write(str(message))

        except Exception as exc:
            self.output.write(
                f"[bold #e06c75]Error:[/bold #e06c75] {exc}",
            )

    def action_logs(self) -> None:
        self.output.focus()
