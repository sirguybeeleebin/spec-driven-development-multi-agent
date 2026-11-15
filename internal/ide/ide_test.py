from __future__ import annotations

import asyncio
import json
import os
import sys
import threading
import time
from pathlib import Path
from typing import Any

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import QApplication

from internal.ide.ide import (
    IDE,
    CodeEditor,
    FileTree,
    IPCClient,
    IPCRequest,
    Terminal,
)
from internal.models import Actions, Actors, MessageTypes

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope="session")
def app() -> QApplication:
    application = QApplication.instance()

    if application is None:
        application = QApplication([])

    return application


@pytest.fixture
def root(tmp_path: Path) -> Path:
    return tmp_path


@pytest.fixture
def file_tree(root: Path, app: QApplication) -> FileTree:
    return FileTree(root=root)


@pytest.fixture
def editor(app: QApplication) -> CodeEditor:
    return CodeEditor()


@pytest.fixture
def terminal(root: Path, app: QApplication) -> Terminal:
    return Terminal(root=root)


@pytest.fixture
def socket_path(root: Path) -> Path:
    return root / "ide-test.sock"


@pytest.fixture
def ide(
    file_tree: FileTree,
    editor: CodeEditor,
    terminal: Terminal,
    socket_path: Path,
) -> IDE:
    return IDE(
        file_tree=file_tree,
        editor=editor,
        terminal=terminal,
        ipc_client=IPCClient(socket_path=socket_path),
    )


# ---------------------------------------------------------------------------
# Real Unix socket IPC server
# ---------------------------------------------------------------------------


class TestIPCServer:
    def __init__(self, socket_path: Path) -> None:
        self.socket_path = socket_path
        self.thread: threading.Thread | None = None
        self.loop: asyncio.AbstractEventLoop | None = None
        self.server: asyncio.Server | None = None
        self.stop_event: asyncio.Event | None = None
        self.ready = threading.Event()
        self.errors: list[BaseException] = []

    def start(self) -> None:
        self.thread = threading.Thread(
            target=self._run,
            daemon=True,
        )
        self.thread.start()

        if not self.ready.wait(timeout=3):
            raise RuntimeError("IPC test server failed to start")

        if self.errors:
            raise RuntimeError("IPC test server failed") from self.errors[0]

    def stop(self) -> None:
        if self.loop is not None and self.stop_event is not None:
            self.loop.call_soon_threadsafe(self.stop_event.set)

        if self.thread is not None:
            self.thread.join(timeout=3)

            if self.thread.is_alive():
                raise RuntimeError("IPC test server did not stop")

    def _run(self) -> None:
        try:
            asyncio.run(self._serve())
        except BaseException as error:
            self.errors.append(error)
            self.ready.set()

    async def _serve(self) -> None:
        self.loop = asyncio.get_running_loop()
        self.stop_event = asyncio.Event()

        self.socket_path.unlink(missing_ok=True)

        self.server = await asyncio.start_unix_server(
            self.handle_connection,
            path=str(self.socket_path),
        )

        self.ready.set()

        await self.stop_event.wait()

        self.server.close()
        await self.server.wait_closed()

    async def handle_connection(
        self,
        reader: asyncio.StreamReader,
        writer: asyncio.StreamWriter,
    ) -> None:
        try:
            line = await asyncio.wait_for(reader.readline(), timeout=3)

            if not line:
                return

            request = json.loads(line)
            request_id = request["request_id"]
            args = request.get("args", {})
            mode = args.get("test_mode", "completed")

            if mode == "event":
                await self.send(
                    writer,
                    {
                        "request_id": request_id,
                        "type": MessageTypes.EVENT,
                        "data": "Test event",
                    },
                )

            elif mode == "wrong_request_id":
                await self.send(
                    writer,
                    {
                        "request_id": "another-request",
                        "type": MessageTypes.RESPONSE,
                        "status": "completed",
                        "data": {"ignored": True},
                    },
                )

            elif mode == "error":
                await self.send(
                    writer,
                    {
                        "request_id": request_id,
                        "type": MessageTypes.ERROR,
                        "message": "Test IPC error",
                    },
                )
                return

            elif mode == "delay":
                await asyncio.sleep(0.3)

            await self.send(
                writer,
                {
                    "request_id": request_id,
                    "type": MessageTypes.RESPONSE,
                    "status": "completed",
                    "data": {
                        "actor": request["actor"],
                        "action": request["action"],
                        "root": request["root"],
                        "args": args,
                    },
                },
            )

        except (TimeoutError, ConnectionError, json.JSONDecodeError):
            return
        finally:
            writer.close()
            await writer.wait_closed()

    @staticmethod
    async def send(
        writer: asyncio.StreamWriter,
        message: dict[str, Any],
    ) -> None:
        writer.write((json.dumps(message, ensure_ascii=False) + "\n").encode("utf-8"))
        await writer.drain()

    def __enter__(self) -> TestIPCServer:
        self.start()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: object,
    ) -> None:
        self.stop()


@pytest.fixture
def ipc_server(socket_path: Path):
    with TestIPCServer(socket_path) as server:
        yield server


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def wait_until(
    app: QApplication,
    predicate,
    timeout: int = 3000,
) -> None:
    deadline = time.monotonic() + timeout / 1000

    while time.monotonic() < deadline:
        app.processEvents()

        if predicate():
            return

        time.sleep(0.01)

    app.processEvents()
    assert predicate(), "Condition was not satisfied before timeout"


def make_request(
    *,
    actor: str = Actors.TASK,
    action: str = Actions.LIST,
    root: str = "/project",
    args: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "request_id": f"request-{time.monotonic_ns()}",
        "actor": actor,
        "action": action,
        "root": root,
        "args": args or {},
    }


def send_and_wait(
    client: IPCClient,
    request: dict[str, Any],
    app: QApplication,
) -> tuple[list[Any], list[str], list[Any]]:
    completed: list[Any] = []
    failed: list[str] = []
    events: list[Any] = []

    client.completed.connect(completed.append)
    client.failed.connect(failed.append)
    client.event_received.connect(events.append)

    client.send(request)

    wait_until(
        app,
        lambda: bool(completed) or bool(failed),
    )
    wait_until(app, lambda: client._thread is None)

    return completed, failed, events


# ---------------------------------------------------------------------------
# FileTree
# ---------------------------------------------------------------------------


def test_file_tree_uses_project_root(
    file_tree: FileTree,
    root: Path,
) -> None:
    assert file_tree.root == root.resolve()


def test_file_tree_displays_project_root(
    file_tree: FileTree,
    root: Path,
) -> None:
    assert file_tree.tree.rootIndex().isValid()
    assert file_tree.model.filePath(file_tree.tree.rootIndex()) == str(root.resolve())


def test_file_tree_emits_selected_file(
    file_tree: FileTree,
    root: Path,
) -> None:
    path = root / "example.py"
    path.write_text("print('hello')", encoding="utf-8")

    selected: list[Path] = []
    file_tree.file_selected.connect(selected.append)

    index = file_tree.model.index(str(path))
    file_tree.on_double_clicked(index)

    assert selected == [path]


def test_file_tree_does_not_emit_directory(
    file_tree: FileTree,
    root: Path,
) -> None:
    directory = root / "package"
    directory.mkdir()

    selected: list[Path] = []
    file_tree.file_selected.connect(selected.append)

    index = file_tree.model.index(str(directory))
    file_tree.on_double_clicked(index)

    assert selected == []


# ---------------------------------------------------------------------------
# CodeEditor
# ---------------------------------------------------------------------------


def test_editor_starts_empty(editor: CodeEditor) -> None:
    assert editor.current_file is None
    assert editor.text_edit.toPlainText() == ""
    assert not editor.is_modified()


def test_editor_opens_file(
    editor: CodeEditor,
    root: Path,
) -> None:
    path = root / "example.py"
    path.write_text("print('hello')", encoding="utf-8")

    editor.open_file(path)

    assert editor.current_file == path.resolve()
    assert editor.text_edit.toPlainText() == "print('hello')"
    assert not editor.is_modified()


def test_editor_preserves_unicode(
    editor: CodeEditor,
    root: Path,
) -> None:
    path = root / "example.py"
    path.write_text("Привет, мир! 🚀", encoding="utf-8")

    editor.open_file(path)

    assert editor.text_edit.toPlainText() == "Привет, мир! 🚀"


def test_editor_open_file_resets_modification_state(
    editor: CodeEditor,
    root: Path,
) -> None:
    editor.text_edit.insertPlainText("modified")

    path = root / "example.py"
    path.write_text("original", encoding="utf-8")

    editor.open_file(path)

    assert editor.text_edit.toPlainText() == "original"
    assert not editor.is_modified()


def test_editor_open_missing_file_raises(
    editor: CodeEditor,
    root: Path,
) -> None:
    with pytest.raises(FileNotFoundError):
        editor.open_file(root / "missing.py")


def test_editor_save_current_file(
    editor: CodeEditor,
    root: Path,
) -> None:
    path = root / "example.py"
    path.write_text("original", encoding="utf-8")

    editor.open_file(path)
    editor.text_edit.setPlainText("modified")
    editor.save_file()

    assert path.read_text(encoding="utf-8") == "modified"
    assert editor.current_file == path.resolve()
    assert not editor.is_modified()


def test_editor_save_file_as(
    editor: CodeEditor,
    root: Path,
) -> None:
    path = root / "new.py"

    editor.text_edit.setPlainText("print('hello')")
    editor.save_file(path)

    assert path.read_text(encoding="utf-8") == "print('hello')"
    assert editor.current_file == path.resolve()
    assert not editor.is_modified()


def test_editor_save_without_file_raises(
    editor: CodeEditor,
) -> None:
    with pytest.raises(ValueError, match="No file selected"):
        editor.save_file()


def test_editor_emits_file_changed(
    editor: CodeEditor,
    root: Path,
) -> None:
    path = root / "example.py"
    path.write_text("content", encoding="utf-8")

    changed: list[Path] = []
    editor.file_changed.connect(changed.append)

    editor.open_file(path)

    assert changed == [path.resolve()]


def test_editor_emits_modification_changed(
    editor: CodeEditor,
) -> None:
    changes: list[bool] = []
    editor.modification_changed.connect(changes.append)

    editor.text_edit.insertPlainText("modified")

    assert changes == [True]


# ---------------------------------------------------------------------------
# Terminal
# ---------------------------------------------------------------------------


def test_terminal_uses_project_root(
    terminal: Terminal,
    root: Path,
) -> None:
    assert terminal.root == root.resolve()
    assert terminal.working_directory == root.resolve()
    assert terminal.process.workingDirectory() == str(root.resolve())


def test_terminal_changes_directory(
    terminal: Terminal,
    root: Path,
) -> None:
    directory = root / "package"
    directory.mkdir()

    terminal.change_directory(str(directory))

    assert terminal.working_directory == directory.resolve()
    assert terminal.process.workingDirectory() == str(directory.resolve())


def test_terminal_changes_to_home_directory(
    terminal: Terminal,
) -> None:
    terminal.change_directory("")

    assert terminal.working_directory == Path.home().resolve()


def test_terminal_resolves_relative_directory(
    terminal: Terminal,
    root: Path,
) -> None:
    directory = root / "package"
    directory.mkdir()

    terminal.change_directory("package")

    assert terminal.working_directory == directory.resolve()


def test_terminal_rejects_missing_directory(
    terminal: Terminal,
    root: Path,
) -> None:
    original = terminal.working_directory

    terminal.change_directory(str(root / "missing"))

    assert terminal.working_directory == original
    assert "Directory does not exist" in terminal.output.toPlainText()


def test_terminal_ignores_empty_command(
    terminal: Terminal,
) -> None:
    terminal.input.setPlainText("   ")
    terminal.execute()

    assert terminal.process.state().name == "NotRunning"


def test_terminal_executes_command(
    terminal: Terminal,
    app: QApplication,
) -> None:
    command = "echo terminal-test" if sys.platform == "win32" else "printf terminal-test"

    terminal.input.setPlainText(command)
    terminal.execute()

    wait_until(
        app,
        lambda: terminal.process.state().name == "NotRunning" and "terminal-test" in terminal.output.toPlainText(),
    )

    assert "terminal-test" in terminal.output.toPlainText()
    assert "Process finished with exit code 0" in terminal.output.toPlainText()


def test_terminal_reads_standard_error(
    terminal: Terminal,
    app: QApplication,
) -> None:
    if sys.platform == "win32":
        pytest.skip("stderr command differs on Windows")

    terminal.input.setPlainText("echo terminal-error >&2")
    terminal.execute()

    wait_until(
        app,
        lambda: terminal.process.state().name == "NotRunning" and "terminal-error" in terminal.output.toPlainText(),
    )

    assert "terminal-error" in terminal.output.toPlainText()


def test_terminal_rejects_second_command_while_running(
    terminal: Terminal,
    app: QApplication,
) -> None:
    command = "ping -n 5 127.0.0.1" if sys.platform == "win32" else "sleep 2"

    terminal.input.setPlainText(command)
    terminal.execute()

    assert terminal.process.waitForStarted(1000)

    terminal.input.setPlainText("echo ignored")
    terminal.execute()

    assert "A process is already running" in terminal.output.toPlainText()

    terminal.process.kill()
    terminal.process.waitForFinished(1000)
    app.processEvents()


def test_terminal_append_output_string(
    terminal: Terminal,
) -> None:
    terminal.append_output("hello")

    assert "hello" in terminal.output.toPlainText()


def test_terminal_append_output_object(
    terminal: Terminal,
) -> None:
    terminal.append_output({"status": "completed"})

    assert '"status": "completed"' in terminal.output.toPlainText()


# ---------------------------------------------------------------------------
# IPCRequest
# ---------------------------------------------------------------------------


def test_ipc_request_sends_request_and_receives_response(
    ipc_server: TestIPCServer,
    socket_path: Path,
    app: QApplication,
) -> None:
    request = make_request()

    completed: list[Any] = []
    failed: list[str] = []

    worker = IPCRequest(
        socket_path=socket_path,
        request=request,
    )
    worker.completed.connect(completed.append)
    worker.failed.connect(failed.append)

    worker.start()

    assert worker.wait(3000)
    app.processEvents()

    assert completed == [
        {
            "actor": Actors.TASK,
            "action": Actions.LIST,
            "root": "/project",
            "args": {},
        }
    ]
    assert failed == []


def test_ipc_request_receives_event_before_response(
    ipc_server: TestIPCServer,
    socket_path: Path,
    app: QApplication,
) -> None:
    request = make_request(args={"test_mode": "event"})

    events: list[Any] = []
    completed: list[Any] = []
    failed: list[str] = []

    worker = IPCRequest(
        socket_path=socket_path,
        request=request,
    )
    worker.event_received.connect(events.append)
    worker.completed.connect(completed.append)
    worker.failed.connect(failed.append)

    worker.start()

    assert worker.wait(3000)
    app.processEvents()

    assert events == ["Test event"]
    assert completed[0]["args"] == {"test_mode": "event"}
    assert failed == []


def test_ipc_request_ignores_other_request_ids(
    ipc_server: TestIPCServer,
    socket_path: Path,
    app: QApplication,
) -> None:
    request = make_request(args={"test_mode": "wrong_request_id"})

    completed: list[Any] = []
    failed: list[str] = []

    worker = IPCRequest(
        socket_path=socket_path,
        request=request,
    )
    worker.completed.connect(completed.append)
    worker.failed.connect(failed.append)

    worker.start()

    assert worker.wait(3000)
    app.processEvents()

    assert len(completed) == 1
    assert completed[0]["args"] == {"test_mode": "wrong_request_id"}
    assert failed == []


def test_ipc_request_receives_server_error(
    ipc_server: TestIPCServer,
    socket_path: Path,
    app: QApplication,
) -> None:
    request = make_request(args={"test_mode": "error"})

    completed: list[Any] = []
    failed: list[str] = []

    worker = IPCRequest(
        socket_path=socket_path,
        request=request,
    )
    worker.completed.connect(completed.append)
    worker.failed.connect(failed.append)

    worker.start()

    assert worker.wait(3000)
    app.processEvents()

    assert completed == []
    assert failed == ["Test IPC error"]


def test_ipc_request_reports_missing_socket(
    root: Path,
    app: QApplication,
) -> None:
    worker = IPCRequest(
        socket_path=root / "missing.sock",
        request=make_request(),
    )

    completed: list[Any] = []
    failed: list[str] = []

    worker.completed.connect(completed.append)
    worker.failed.connect(failed.append)

    worker.start()

    assert worker.wait(3000)
    app.processEvents()

    assert completed == []
    assert len(failed) == 1
    assert failed[0]


# ---------------------------------------------------------------------------
# IPCClient
# ---------------------------------------------------------------------------


def test_ipc_client_uses_socket_path(socket_path: Path) -> None:
    client = IPCClient(socket_path=socket_path)

    assert client.socket_path == socket_path


def test_ipc_client_sends_request(
    ipc_server: TestIPCServer,
    socket_path: Path,
    app: QApplication,
) -> None:
    client = IPCClient(socket_path=socket_path)

    completed, failed, _ = send_and_wait(
        client,
        make_request(),
        app,
    )

    assert completed[0]["actor"] == Actors.TASK
    assert completed[0]["action"] == Actions.LIST
    assert failed == []


def test_ipc_client_forwards_events(
    ipc_server: TestIPCServer,
    socket_path: Path,
    app: QApplication,
) -> None:
    client = IPCClient(socket_path=socket_path)

    completed, failed, events = send_and_wait(
        client,
        make_request(args={"test_mode": "event"}),
        app,
    )

    assert events == ["Test event"]
    assert completed[0]["args"] == {"test_mode": "event"}
    assert failed == []


def test_ipc_client_forwards_errors(
    ipc_server: TestIPCServer,
    socket_path: Path,
    app: QApplication,
) -> None:
    client = IPCClient(socket_path=socket_path)

    completed: list[Any] = []
    failed: list[str] = []

    client.completed.connect(completed.append)
    client.failed.connect(failed.append)

    client.send(make_request(args={"test_mode": "error"}))

    wait_until(app, lambda: bool(failed))
    wait_until(app, lambda: client._thread is None)

    assert completed == []
    assert failed == ["Test IPC error"]


def test_ipc_client_rejects_parallel_request(
    ipc_server: TestIPCServer,
    socket_path: Path,
    app: QApplication,
) -> None:
    client = IPCClient(socket_path=socket_path)

    completed: list[Any] = []
    failed: list[str] = []

    client.completed.connect(completed.append)
    client.failed.connect(failed.append)

    client.send(make_request(args={"test_mode": "delay"}))

    assert client._thread is not None
    assert client._thread.isRunning()

    client.send(make_request())

    assert failed == ["Another IPC request is already running"]

    wait_until(app, lambda: bool(completed))
    wait_until(app, lambda: client._thread is None)

    assert len(completed) == 1


def test_ipc_client_can_send_next_request_after_completion(
    ipc_server: TestIPCServer,
    socket_path: Path,
    app: QApplication,
) -> None:
    client = IPCClient(socket_path=socket_path)

    completed: list[Any] = []
    failed: list[str] = []

    client.completed.connect(completed.append)
    client.failed.connect(failed.append)

    client.send(make_request())

    wait_until(app, lambda: len(completed) == 1)
    wait_until(app, lambda: client._thread is None)

    client.send(
        make_request(
            actor=Actors.WORKFLOW,
            action=Actions.LIST,
        )
    )

    wait_until(app, lambda: len(completed) == 2)
    wait_until(app, lambda: client._thread is None)

    assert completed[1]["actor"] == Actors.WORKFLOW
    assert failed == []


# ---------------------------------------------------------------------------
# IDE construction
# ---------------------------------------------------------------------------


def test_ide_uses_injected_components(
    ide: IDE,
    file_tree: FileTree,
    editor: CodeEditor,
    terminal: Terminal,
) -> None:
    assert ide.file_tree is file_tree
    assert ide.editor is editor
    assert ide.terminal is terminal
    assert isinstance(ide.ipc_client, IPCClient)


def test_ide_initializes_window_title(ide: IDE) -> None:
    assert ide.windowTitle() == "SDDMA IDE"


def test_ide_creates_central_widget(ide: IDE) -> None:
    assert ide.centralWidget() is not None


def test_ide_creates_menus(ide: IDE) -> None:
    menus = [action.text() for action in ide.menuBar().actions()]

    assert menus == ["File", "Task", "Workflow", "Task Builder"]


def test_ide_creates_request(
    ide: IDE,
    root: Path,
) -> None:
    request = ide.create_request(
        actor=Actors.TASK,
        action=Actions.RUN,
        args={"task_id": "001"},
    )

    assert request["request_id"]
    assert request["actor"] == Actors.TASK
    assert request["action"] == Actions.RUN
    assert request["root"] == str(root.resolve())
    assert request["args"] == {"task_id": "001"}


def test_ide_creates_request_with_empty_args(ide: IDE) -> None:
    request = ide.create_request(
        actor=Actors.TASK,
        action=Actions.LIST,
    )

    assert request["args"] == {}


def test_ide_creates_unique_request_ids(ide: IDE) -> None:
    first = ide.create_request(
        actor=Actors.TASK,
        action=Actions.LIST,
    )
    second = ide.create_request(
        actor=Actors.TASK,
        action=Actions.LIST,
    )

    assert first["request_id"] != second["request_id"]


# ---------------------------------------------------------------------------
# IDE -> IPC -> real Unix socket
# ---------------------------------------------------------------------------


def test_ide_task_list_reaches_ipc_server(
    ide: IDE,
    ipc_server: TestIPCServer,
    app: QApplication,
) -> None:
    ide.ipc_client.socket_path = ipc_server.socket_path

    ide.task_list()

    wait_until(
        app,
        lambda: '"actor"' in ide.terminal.output.toPlainText(),
    )

    output = ide.terminal.output.toPlainText()
    assert Actors.TASK in output
    assert Actions.LIST in output


def test_ide_workflow_list_reaches_ipc_server(
    ide: IDE,
    ipc_server: TestIPCServer,
    app: QApplication,
) -> None:
    ide.ipc_client.socket_path = ipc_server.socket_path

    ide.workflow_list()

    wait_until(
        app,
        lambda: '"actor"' in ide.terminal.output.toPlainText(),
    )

    output = ide.terminal.output.toPlainText()
    assert Actors.WORKFLOW in output
    assert Actions.LIST in output


def test_ide_forwards_ipc_event_to_terminal(
    ide: IDE,
    ipc_server: TestIPCServer,
    app: QApplication,
) -> None:
    ide.ipc_client.socket_path = ipc_server.socket_path

    request = ide.create_request(
        actor=Actors.TASK,
        action=Actions.RUN,
        args={"test_mode": "event"},
    )
    ide.send_request(request)

    wait_until(
        app,
        lambda: "Test event" in ide.terminal.output.toPlainText(),
    )

    assert "Test event" in ide.terminal.output.toPlainText()


def test_ide_forwards_ipc_result_to_terminal(
    ide: IDE,
    ipc_server: TestIPCServer,
    app: QApplication,
) -> None:
    ide.ipc_client.socket_path = ipc_server.socket_path

    request = ide.create_request(
        actor=Actors.TASK,
        action=Actions.LIST,
    )
    ide.send_request(request)

    wait_until(
        app,
        lambda: '"actor"' in ide.terminal.output.toPlainText(),
    )

    assert Actors.TASK in ide.terminal.output.toPlainText()


def test_ide_sends_task_run_request_without_dialog(
    ide: IDE,
    ipc_server: TestIPCServer,
    app: QApplication,
) -> None:
    ide.ipc_client.socket_path = ipc_server.socket_path

    ide.send_request(
        ide.create_request(
            actor=Actors.TASK,
            action=Actions.RUN,
            args={"task_id": "task-001"},
        )
    )

    wait_until(
        app,
        lambda: "task-001" in ide.terminal.output.toPlainText(),
    )

    assert "task-001" in ide.terminal.output.toPlainText()


def test_ide_sends_task_cancel_request_without_dialog(
    ide: IDE,
    ipc_server: TestIPCServer,
    app: QApplication,
) -> None:
    ide.ipc_client.socket_path = ipc_server.socket_path

    ide.send_request(
        ide.create_request(
            actor=Actors.TASK,
            action=Actions.CANCEL,
            args={"task_id": "task-001"},
        )
    )

    wait_until(
        app,
        lambda: "task-001" in ide.terminal.output.toPlainText(),
    )

    assert "task-001" in ide.terminal.output.toPlainText()


def test_ide_sends_workflow_run_request_without_dialog(
    ide: IDE,
    ipc_server: TestIPCServer,
    app: QApplication,
) -> None:
    ide.ipc_client.socket_path = ipc_server.socket_path

    ide.send_request(
        ide.create_request(
            actor=Actors.WORKFLOW,
            action=Actions.RUN,
            args={"workflow_id": "workflow-001"},
        )
    )

    wait_until(
        app,
        lambda: "workflow-001" in ide.terminal.output.toPlainText(),
    )

    assert "workflow-001" in ide.terminal.output.toPlainText()


def test_ide_sends_workflow_cancel_request_without_dialog(
    ide: IDE,
    ipc_server: TestIPCServer,
    app: QApplication,
) -> None:
    ide.ipc_client.socket_path = ipc_server.socket_path

    ide.send_request(
        ide.create_request(
            actor=Actors.WORKFLOW,
            action=Actions.CANCEL,
            args={"workflow_id": "workflow-001"},
        )
    )

    wait_until(
        app,
        lambda: "workflow-001" in ide.terminal.output.toPlainText(),
    )

    assert "workflow-001" in ide.terminal.output.toPlainText()


# ---------------------------------------------------------------------------
# IDE file operations: direct paths, no dialogs
# ---------------------------------------------------------------------------


def test_ide_file_tree_opens_file(
    ide: IDE,
    root: Path,
) -> None:
    path = root / "example.py"
    path.write_text("print('hello')", encoding="utf-8")

    ide.file_tree.file_selected.emit(path)

    assert ide.editor.current_file == path.resolve()
    assert ide.editor.text_edit.toPlainText() == "print('hello')"


def test_ide_open_file_uses_supplied_path(
    ide: IDE,
    root: Path,
) -> None:
    path = root / "example.py"
    path.write_text("content", encoding="utf-8")

    ide.open_file(path)

    assert ide.editor.current_file == path.resolve()
    assert ide.editor.text_edit.toPlainText() == "content"


def test_ide_updates_title_when_file_opened(
    ide: IDE,
    root: Path,
) -> None:
    path = root / "example.py"
    path.write_text("content", encoding="utf-8")

    ide.open_file(path)

    assert ide.windowTitle() == "example.py - SDDMA IDE"


def test_ide_marks_modified_file_in_title(
    ide: IDE,
    root: Path,
) -> None:
    path = root / "example.py"
    path.write_text("content", encoding="utf-8")

    ide.open_file(path)
    ide.editor.text_edit.insertPlainText("modified")

    assert ide.windowTitle() == "*example.py - SDDMA IDE"


def test_ide_save_file_saves_current_file(
    ide: IDE,
    root: Path,
) -> None:
    path = root / "example.py"
    path.write_text("original", encoding="utf-8")

    ide.open_file(path)
    ide.editor.text_edit.setPlainText("modified")

    ide.save_file()

    assert path.read_text(encoding="utf-8") == "modified"
    assert not ide.editor.is_modified()


def test_ide_save_as_is_supported_by_editor_without_dialog(
    ide: IDE,
    root: Path,
) -> None:
    path = root / "new.py"

    ide.editor.text_edit.setPlainText("content")
    ide.editor.save_file(path)

    assert path.read_text(encoding="utf-8") == "content"
    assert ide.editor.current_file == path.resolve()


# ---------------------------------------------------------------------------
# IDE unsaved changes: non-modal state only
# ---------------------------------------------------------------------------


def test_ide_confirm_discard_changes_without_modifications(
    ide: IDE,
) -> None:
    assert ide.confirm_discard_changes()


def test_ide_close_event_accepts_unmodified_document(
    ide: IDE,
) -> None:
    event = QCloseEvent()

    ide.closeEvent(event)

    assert event.isAccepted()


# ---------------------------------------------------------------------------
# Task Builder request payloads
#
# builder_action() opens input dialogs by design. These tests deliberately
# test the IPC boundary directly, without opening UI dialogs or requiring
# user interaction.
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("action", "args"),
    [
        (Actions.GET_STATE, {"task_id": "task-001"}),
        (
            Actions.MESSAGE,
            {
                "task_id": "task-001",
                "section": "Goal",
                "message": "Build a CLI application",
            },
        ),
        (
            Actions.ADD_ITEM,
            {
                "task_id": "task-001",
                "section": "Participants",
                "item": {"name": "Implementer"},
            },
        ),
        (
            Actions.SELECT_ITEM,
            {
                "task_id": "task-001",
                "section": "Participants",
                "item_id": "item-001",
            },
        ),
        (
            Actions.APPROVE_ITEM,
            {
                "task_id": "task-001",
                "section": "Participants",
                "item_id": "item-001",
            },
        ),
        (
            Actions.DELETE_ITEM,
            {
                "task_id": "task-001",
                "section": "Participants",
                "item_id": "item-001",
            },
        ),
        (
            Actions.APPROVE_SECTION,
            {
                "task_id": "task-001",
                "section": "Goal",
            },
        ),
        (
            Actions.SAVE,
            {
                "task_id": "task-001",
                "content": {"goal": "Build an application"},
            },
        ),
    ],
)
def test_ide_sends_task_builder_action(
    ide: IDE,
    ipc_server: TestIPCServer,
    app: QApplication,
    action: str,
    args: dict[str, Any],
) -> None:
    ide.ipc_client.socket_path = ipc_server.socket_path

    ide.send_request(
        ide.create_request(
            actor=Actors.BUILDER,
            action=action,
            args=args,
        )
    )

    wait_until(
        app,
        lambda: '"action"' in ide.terminal.output.toPlainText(),
    )

    output = ide.terminal.output.toPlainText()

    assert action in output
    assert "task-001" in output


# ---------------------------------------------------------------------------
# IDE close event
# ---------------------------------------------------------------------------


def test_ide_close_event_accepts_when_editor_is_unmodified(
    ide: IDE,
) -> None:
    event = QCloseEvent()

    ide.closeEvent(event)

    assert event.isAccepted()
