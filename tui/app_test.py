from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

import pytest
from textual.widgets import (
    Button,
    Footer,
    Header,
    RichLog,
    Static,
)

from models import (
    Component,
    ComponentSelected,
    ComponentSelecting,
    ComponentSelectionFailed,
    ComponentTypes,
    Loaded,
    LoadFailed,
    Loading,
    PreviewGenerating,
    PreviewGenerationFailed,
    Saved,
    SaveFailed,
    Saving,
    Specification,
)
from tui.app import (
    BuilderApp,
    Explorer,
    Workspace,
)


class StubConfigurator:
    def get_definition(
        self,
        definition_path: str,
    ) -> dict[str, Any]:
        return {
            "label": definition_path,
            "widget": "input",
            "editable": True,
        }

    def get_children(
        self,
        definition_path: str,
    ) -> dict[str, dict[str, Any]]:
        return {}


class StubConstructor:
    def __init__(
        self,
        specification: Specification,
    ) -> None:
        self.specification = specification
        self.events: dict[str, list[Any]] = {}
        self.calls: list[tuple[Any, ...]] = []
        self.parent_ids: dict[str, str | None] = {}

    def set_events(
        self,
        method: str,
        *events: Any,
    ) -> None:
        self.events[method] = list(events)

    async def _emit(
        self,
        method: str,
        *args: Any,
    ) -> AsyncIterator[Any]:
        self.calls.append((method, *args))

        for event in self.events.get(method, []):
            yield event

    async def load(self) -> AsyncIterator[Any]:
        async for event in self._emit("load"):
            yield event

    async def get_component(
        self,
        component_id: str,
    ) -> AsyncIterator[Any]:
        async for event in self._emit(
            "get_component",
            component_id,
        ):
            yield event

    async def get_parent_component_id(
        self,
        component_id: str,
    ) -> str | None:
        self.calls.append(
            ("get_parent_component_id", component_id),
        )
        return self.parent_ids.get(component_id)

    async def add_component(
        self,
        parent_component_id: str,
        component_id: str,
        component_type: ComponentTypes,
        name: str,
    ) -> AsyncIterator[Any]:
        async for event in self._emit(
            "add_component",
            parent_component_id,
            component_id,
            component_type,
            name,
        ):
            yield event

    async def delete_component(
        self,
        component_id: str,
    ) -> AsyncIterator[Any]:
        async for event in self._emit(
            "delete_component",
            component_id,
        ):
            yield event

    async def approve_component(
        self,
        component_id: str,
    ) -> AsyncIterator[Any]:
        async for event in self._emit(
            "approve_component",
            component_id,
        ):
            yield event

    async def update_component(
        self,
        component_id: str,
        value: dict[str, Any],
    ) -> AsyncIterator[Any]:
        async for event in self._emit(
            "update_component",
            component_id,
            value,
        ):
            yield event

    async def send_message(
        self,
        component_id: str,
        content: str,
    ) -> AsyncIterator[Any]:
        async for event in self._emit(
            "send_message",
            component_id,
            content,
        ):
            yield event

    async def preview(self) -> AsyncIterator[Any]:
        async for event in self._emit("preview"):
            yield event

    async def save(self) -> AsyncIterator[Any]:
        async for event in self._emit("save"):
            yield event


def make_component(
    component_id: str = "user",
    name: str = "User",
    *,
    component_type: ComponentTypes = ComponentTypes.COMPONENT,
    definition_path: str = "user",
    value: dict[str, Any] | None = None,
    children: list[Component] | None = None,
) -> Component:
    return Component(
        id=component_id,
        type=component_type,
        name=name,
        definition_path=definition_path,
        value=value or {},
        children=children or [],
    )


def make_specification(
    children: list[Component] | None = None,
) -> Specification:
    return Specification(
        id="specification-1",
        name="User Management",
        children=children or [],
    )


def static_text(widget: Static) -> str:
    return str(widget.render())


@pytest.fixture
def specification() -> Specification:
    return make_specification(
        [
            make_component(
                "user",
                "User",
                children=[
                    make_component(
                        "user-name",
                        "Name",
                        component_type=ComponentTypes.FIELD,
                        definition_path="user.name",
                        value={"value": "Alice"},
                    ),
                    make_component(
                        "profile",
                        "Profile",
                    ),
                ],
            ),
        ],
    )


@pytest.fixture
def configurator() -> StubConfigurator:
    return StubConfigurator()


@pytest.fixture
def constructor(
    specification: Specification,
) -> StubConstructor:
    result = StubConstructor(specification)
    result.set_events(
        "load",
        Loading("Loading specification"),
        Loaded(specification),
    )
    return result


@pytest.fixture
def app(
    configurator: StubConfigurator,
    constructor: StubConstructor,
) -> BuilderApp:
    return BuilderApp(configurator, constructor)


# ---------------------------------------------------------------------------
# Application
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_app_has_title_and_subtitle(
    app: BuilderApp,
) -> None:
    assert app.title == "SDDMA"
    assert app.sub_title == "Specification Constructor"


@pytest.mark.asyncio
async def test_app_composes_main_widgets(
    app: BuilderApp,
) -> None:
    async with app.run_test():
        assert app.query_one(Header)
        assert app.query_one(Footer)
        assert app.query_one("#component-tree", Explorer)
        assert app.query_one("#workspace", Workspace)
        assert app.query_one("#logs", RichLog)
        assert app.query_one("#status", Static)


@pytest.mark.asyncio
async def test_app_registers_one_monokai_theme(
    app: BuilderApp,
) -> None:
    async with app.run_test():
        assert app.theme == "one-monokai"


@pytest.mark.asyncio
async def test_app_hides_activity_panel_on_start(
    app: BuilderApp,
) -> None:
    async with app.run_test():
        assert app.query_one("#activity-panel").display is False


# ---------------------------------------------------------------------------
# Loading
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_load_displays_specification(
    app: BuilderApp,
    specification: Specification,
) -> None:
    async with app.run_test():
        explorer = app.query_one(Explorer)

        assert str(explorer.root.label) == specification.name
        assert explorer.root.children


@pytest.mark.asyncio
async def test_load_writes_loading_message_to_logs(
    app: BuilderApp,
) -> None:
    async with app.run_test() as pilot:
        log = app.query_one("#logs", RichLog)
        messages: list[str] = []
        original_write = log.write

        def write(message: object, *args: object, **kwargs: object) -> None:
            messages.append(str(message))
            original_write(message, *args, **kwargs)

        log.write = write  # type: ignore[method-assign]

        await app.on_reload()
        await pilot.pause()

        assert messages
        assert any("Loading" in message for message in messages)


@pytest.mark.asyncio
async def test_load_failure_is_reported(
    app: BuilderApp,
    constructor: StubConstructor,
) -> None:
    constructor.set_events(
        "load",
        LoadFailed("cannot load specification"),
    )

    async with app.run_test():
        await app.on_reload()

        assert (
            static_text(
                app.query_one("#status", Static),
            )
            == "SDDMA | LOAD FAILED"
        )


@pytest.mark.asyncio
async def test_load_without_loaded_event_is_reported(
    app: BuilderApp,
    constructor: StubConstructor,
) -> None:
    constructor.set_events(
        "load",
        Loading("Loading"),
    )

    async with app.run_test():
        await app.on_reload()

        assert (
            static_text(
                app.query_one("#status", Static),
            )
            == "SDDMA | LOAD FAILED"
        )


# ---------------------------------------------------------------------------
# Component selection
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_select_component_displays_component(
    app: BuilderApp,
    constructor: StubConstructor,
    specification: Specification,
) -> None:
    component = specification.children[0]

    constructor.set_events(
        "get_component",
        ComponentSelecting("Selecting component"),
        ComponentSelected(component),
    )

    async with app.run_test():
        await app.on_select(component.id)

        workspace = app.query_one(Workspace)

        assert workspace.component_id == component.id
        assert (
            static_text(
                workspace.query_one(
                    ".component-heading",
                    Static,
                ),
            )
            == component.name
        )


@pytest.mark.asyncio
async def test_select_component_resolves_parent(
    app: BuilderApp,
    constructor: StubConstructor,
    specification: Specification,
) -> None:
    component = specification.children[0]
    constructor.parent_ids[component.id] = "root"

    constructor.set_events(
        "get_component",
        ComponentSelected(component),
    )

    async with app.run_test():
        await app.on_select(component.id)

        assert (
            "get_parent_component_id",
            component.id,
        ) in constructor.calls


@pytest.mark.asyncio
async def test_select_component_failure_is_reported(
    app: BuilderApp,
    constructor: StubConstructor,
) -> None:
    constructor.set_events(
        "get_component",
        ComponentSelectionFailed("component not found"),
    )

    async with app.run_test():
        await app.on_select("missing")

        assert (
            static_text(
                app.query_one("#status", Static),
            )
            == "SDDMA | SELECT COMPONENT FAILED"
        )


@pytest.mark.asyncio
async def test_select_component_without_result_is_reported(
    app: BuilderApp,
    constructor: StubConstructor,
) -> None:
    constructor.set_events("get_component")

    async with app.run_test():
        await app.on_select("missing")

        assert (
            static_text(
                app.query_one("#status", Static),
            )
            == "SDDMA | SELECT COMPONENT FAILED"
        )


# ---------------------------------------------------------------------------
# Workspace
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_workspace_displays_component_fields(
    app: BuilderApp,
    specification: Specification,
) -> None:
    component = specification.children[0]

    async with app.run_test():
        workspace = app.query_one(Workspace)

        await workspace.show_component(
            component,
            parent_component_id=None,
        )

        assert workspace.component_id == component.id
        assert "user-name" in workspace.field_widgets
        assert workspace.field_widgets["user-name"].value == "Alice"


@pytest.mark.asyncio
async def test_workspace_displays_child_components(
    app: BuilderApp,
    specification: Specification,
) -> None:
    component = specification.children[0]

    async with app.run_test():
        workspace = app.query_one(Workspace)

        await workspace.show_component(
            component,
            parent_component_id=None,
        )

        child_button = workspace.query_one(
            ".component-button",
            Button,
        )

        assert child_button.label.plain == "Profile"


@pytest.mark.asyncio
async def test_workspace_displays_back_button_when_parent_exists(
    app: BuilderApp,
    specification: Specification,
) -> None:
    component = specification.children[0]

    async with app.run_test():
        workspace = app.query_one(Workspace)

        await workspace.show_component(
            component,
            parent_component_id="root",
        )

        back_button = workspace.query_one(
            ".back-button",
            Button,
        )

        assert back_button.name == "back"


@pytest.mark.asyncio
async def test_workspace_clear_selection(
    app: BuilderApp,
    specification: Specification,
) -> None:
    component = specification.children[0]

    async with app.run_test():
        workspace = app.query_one(Workspace)

        await workspace.show_component(
            component,
            parent_component_id=None,
        )

        await workspace.clear_selection()

        assert workspace.component_id is None
        assert workspace.field_widgets == {}
        assert workspace.query_one(".workspace-placeholder")


@pytest.mark.asyncio
async def test_workspace_displays_field_component(
    app: BuilderApp,
) -> None:
    field = make_component(
        "name",
        "Name",
        component_type=ComponentTypes.FIELD,
        definition_path="user.name",
        value={"value": "Alice"},
    )

    async with app.run_test():
        workspace = app.query_one(Workspace)

        await workspace.show_component(
            field,
            parent_component_id="user",
        )

        assert workspace.component_id == field.id
        assert field.id in workspace.field_widgets


# ---------------------------------------------------------------------------
# Preview
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_preview_failure_is_reported(
    app: BuilderApp,
    constructor: StubConstructor,
) -> None:
    constructor.set_events(
        "preview",
        PreviewGenerating("Generating preview"),
        PreviewGenerationFailed("preview failed"),
    )

    async with app.run_test():
        await app.on_preview()

        assert (
            static_text(
                app.query_one("#status", Static),
            )
            == "SDDMA | PREVIEW FAILED"
        )


@pytest.mark.asyncio
async def test_preview_without_result_is_reported(
    app: BuilderApp,
    constructor: StubConstructor,
) -> None:
    constructor.set_events(
        "preview",
        PreviewGenerating("Generating preview"),
    )

    async with app.run_test():
        await app.on_preview()

        assert (
            static_text(
                app.query_one("#status", Static),
            )
            == "SDDMA | PREVIEW FAILED"
        )


# ---------------------------------------------------------------------------
# Save
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_save_calls_constructor(
    app: BuilderApp,
    constructor: StubConstructor,
) -> None:
    constructor.set_events(
        "save",
        Saving("Saving specification"),
        Saved(specification_id="specification-1"),
    )

    async with app.run_test():
        await app.on_save()

        assert ("save",) in constructor.calls
        assert (
            static_text(
                app.query_one("#status", Static),
            )
            == "SDDMA | SAVED"
        )


@pytest.mark.asyncio
async def test_save_failure_is_reported(
    app: BuilderApp,
    constructor: StubConstructor,
) -> None:
    constructor.set_events(
        "save",
        Saving("Saving specification"),
        SaveFailed("cannot save"),
    )

    async with app.run_test():
        await app.on_save()

        assert (
            static_text(
                app.query_one("#status", Static),
            )
            == "SDDMA | SAVE FAILED"
        )


@pytest.mark.asyncio
async def test_save_without_saved_event_is_reported(
    app: BuilderApp,
    constructor: StubConstructor,
) -> None:
    constructor.set_events(
        "save",
        Saving("Saving specification"),
    )

    async with app.run_test():
        await app.on_save()

        assert (
            static_text(
                app.query_one("#status", Static),
            )
            == "SDDMA | SAVE FAILED"
        )


# ---------------------------------------------------------------------------
# Output panel
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_toggle_logs_shows_output_panel(
    app: BuilderApp,
) -> None:
    async with app.run_test():
        panel = app.query_one("#activity-panel")

        assert panel.display is False

        app.action_toggle_logs()

        assert panel.display is True
        assert (
            static_text(
                app.query_one("#status", Static),
            )
            == "SDDMA | OUTPUT"
        )


@pytest.mark.asyncio
async def test_toggle_logs_hides_output_panel(
    app: BuilderApp,
) -> None:
    async with app.run_test():
        panel = app.query_one("#activity-panel")

        app.action_toggle_logs()
        app.action_toggle_logs()

        assert panel.display is False
        assert (
            static_text(
                app.query_one("#status", Static),
            )
            == "SDDMA | READY"
        )


# ---------------------------------------------------------------------------
# Reload
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_reload_action_starts_load_worker(
    app: BuilderApp,
) -> None:
    async with app.run_test() as pilot:
        app.action_reload()
        await pilot.pause()

        assert str(app.query_one(Explorer).root.label) == "User Management"
