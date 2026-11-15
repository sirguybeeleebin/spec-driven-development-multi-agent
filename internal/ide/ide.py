from __future__ import annotations

import asyncio
import json
import sys
import uuid
from pathlib import Path
from typing import override

from PySide6.QtCore import QModelIndex, QObject, QProcess, Qt, QThread, Signal
from PySide6.QtGui import QAction, QCloseEvent, QKeyEvent
from PySide6.QtWidgets import (
    QFileDialog,
    QFileSystemModel,
    QInputDialog,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QSplitter,
    QTreeView,
    QVBoxLayout,
    QWidget,
)

from internal.ipc.channel import IPChannel
from internal.models import Actions, Actors, MessageTypes


class FileTree(QWidget):
    file_selected = Signal(Path)

    def __init__(self, *, root: Path) -> None:
        super().__init__()

        self.root = root.resolve()

        self.model = QFileSystemModel(self)
        self.model.setRootPath(str(self.root))

        self.tree = QTreeView(self)
        self.tree.setModel(self.model)
        self.tree.setRootIndex(self.model.index(str(self.root)))
        self.tree.setHeaderHidden(True)

        for column in range(1, self.model.columnCount()):
            self.tree.hideColumn(column)

        self.tree.doubleClicked.connect(self.on_double_clicked)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.tree)

    def on_double_clicked(self, index: QModelIndex) -> None:
        path = Path(self.model.filePath(index))

        if path.is_file():
            self.file_selected.emit(path)


class CodeEditor(QWidget):
    modification_changed = Signal(bool)
    file_changed = Signal(Path)

    def __init__(self) -> None:
        super().__init__()

        self.current_file: Path | None = None

        self.text_edit = QPlainTextEdit(self)
        self.text_edit.document().modificationChanged.connect(self.modification_changed.emit)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.text_edit)

    def open_file(self, path: Path) -> None:
        path = path.resolve()
        content = path.read_text(encoding="utf-8")

        self.text_edit.setPlainText(content)
        self.text_edit.document().setModified(False)

        self.current_file = path
        self.file_changed.emit(path)

    def save_file(self, path: Path | None = None) -> None:
        target = path or self.current_file

        if target is None:
            raise ValueError("No file selected")

        target = target.resolve()
        target.write_text(
            self.text_edit.toPlainText(),
            encoding="utf-8",
        )

        self.current_file = target
        self.text_edit.document().setModified(False)
        self.file_changed.emit(target)

    def is_modified(self) -> bool:
        return self.text_edit.document().isModified()


class Terminal(QWidget):
    def __init__(self, *, root: Path) -> None:
        super().__init__()

        self.root = root.resolve()
        self.working_directory = self.root

        self.output = QPlainTextEdit(self)
        self.output.setReadOnly(True)

        self.input = QPlainTextEdit(self)
        self.input.setMaximumHeight(70)
        self.input.keyPressEvent = self.on_key_press

        self.process = QProcess(self)
        self.process.setWorkingDirectory(str(self.working_directory))

        self.process.readyReadStandardOutput.connect(self.read_output)
        self.process.readyReadStandardError.connect(self.read_error)
        self.process.finished.connect(self.process_finished)
        self.process.errorOccurred.connect(self.process_error)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.output)
        layout.addWidget(self.input)

        self.show_prompt()

    def append_output(self, value: object) -> None:
        if isinstance(value, str):
            text = value
        else:
            text = json.dumps(value, ensure_ascii=False, indent=2)

        self.output.appendPlainText(text)

    def show_prompt(self) -> None:
        self.output.appendPlainText(f"{self.working_directory}>")

    def on_key_press(self, event: QKeyEvent) -> None:
        if (
            event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter)
            and not event.modifiers() & Qt.KeyboardModifier.ShiftModifier
        ):
            self.execute()
            return

        QPlainTextEdit.keyPressEvent(self.input, event)

    def execute(self) -> None:
        command = self.input.toPlainText().strip()
        self.input.clear()

        if not command:
            return

        self.output.appendPlainText(f"{self.working_directory}> {command}")

        if command.startswith("cd"):
            self.change_directory(command[2:].strip())
            return

        if self.process.state() != QProcess.ProcessState.NotRunning:
            self.append_output("A process is already running")
            return

        if sys.platform == "win32":
            self.process.start("cmd.exe", ["/C", command])
        else:
            self.process.start("/bin/bash", ["-lc", command])

    def change_directory(self, value: str) -> None:
        if not value:
            target = Path.home()
        else:
            target = Path(value).expanduser()

            if not target.is_absolute():
                target = self.working_directory / target

        target = target.resolve()

        if not target.is_dir():
            self.append_output(f"Directory does not exist: {target}")
            return

        self.set_working_directory(target)

    def set_working_directory(self, path: Path) -> None:
        self.working_directory = path.resolve()
        self.process.setWorkingDirectory(str(self.working_directory))
        self.show_prompt()

    def read_output(self) -> None:
        data = bytes(self.process.readAllStandardOutput())
        self.append_output(data.decode(errors="replace").rstrip())

    def read_error(self) -> None:
        data = bytes(self.process.readAllStandardError())
        self.append_output(data.decode(errors="replace").rstrip())

    def process_finished(
        self,
        exit_code: int,
        exit_status: QProcess.ExitStatus,
    ) -> None:
        self.append_output(f"Process finished with exit code {exit_code}")
        self.show_prompt()

    def process_error(self, error: QProcess.ProcessError) -> None:
        self.append_output(f"Process error: {self.process.errorString()}")


class IPCRequest(QThread):
    event_received = Signal(object)
    completed = Signal(object)
    failed = Signal(str)

    def __init__(
        self,
        *,
        socket_path: Path,
        request: dict,
    ) -> None:
        super().__init__()

        self.socket_path = socket_path
        self.request = request

    @override
    def run(self) -> None:
        asyncio.run(self.execute())

    async def execute(self) -> None:
        try:
            async with IPChannel(self.socket_path) as channel:
                await channel.send(self.request)

                while True:
                    response = await channel.receive()

                    if response["request_id"] != self.request["request_id"]:
                        continue

                    match response["type"]:
                        case MessageTypes.RESPONSE:
                            if response.get("status") == "completed":
                                self.completed.emit(response.get("data", {}))
                                return

                        case MessageTypes.EVENT:
                            self.event_received.emit(response.get("data"))

                        case MessageTypes.ERROR:
                            raise RuntimeError(
                                response.get(
                                    "message",
                                    "IPC request failed",
                                )
                            )

        except Exception as error:
            self.failed.emit(str(error))


class IPCClient(QObject):
    event_received = Signal(object)
    completed = Signal(object)
    failed = Signal(str)

    def __init__(self, *, socket_path: Path) -> None:
        super().__init__()

        self.socket_path = socket_path
        self._thread: IPCRequest | None = None

    def send(self, request: dict) -> None:
        if self._thread is not None and self._thread.isRunning():
            self.failed.emit("Another IPC request is already running")
            return

        thread = IPCRequest(
            socket_path=self.socket_path,
            request=request,
        )

        self._thread = thread

        thread.event_received.connect(self.event_received)
        thread.completed.connect(self.completed)
        thread.failed.connect(self.failed)
        thread.finished.connect(self.on_finished)

        thread.start()

    def on_finished(self) -> None:
        thread = self._thread
        self._thread = None

        if thread is not None:
            thread.deleteLater()


class IDE(QMainWindow):
    def __init__(
        self,
        *,
        file_tree: FileTree,
        editor: CodeEditor,
        terminal: Terminal,
        ipc_client: IPCClient,
    ) -> None:
        super().__init__()

        self.file_tree = file_tree
        self.editor = editor
        self.terminal = terminal
        self.ipc_client = ipc_client

        self.setWindowTitle("SDDMA IDE")
        self.resize(1400, 900)

        self.create_layout()
        self.create_menu()
        self.connect_signals()

    def create_layout(self) -> None:
        editor_splitter = QSplitter(Qt.Orientation.Vertical)
        editor_splitter.addWidget(self.editor)
        editor_splitter.addWidget(self.terminal)
        editor_splitter.setSizes([650, 250])

        main_splitter = QSplitter(Qt.Orientation.Horizontal)
        main_splitter.addWidget(self.file_tree)
        main_splitter.addWidget(editor_splitter)
        main_splitter.setSizes([250, 1150])

        self.setCentralWidget(main_splitter)

    def create_menu(self) -> None:
        file_menu = self.menuBar().addMenu("File")

        open_action = QAction("Open", self)
        open_action.setShortcut("Ctrl+O")
        open_action.triggered.connect(self.open_file_dialog)

        save_action = QAction("Save", self)
        save_action.setShortcut("Ctrl+S")
        save_action.triggered.connect(self.save_file)

        save_as_action = QAction("Save As", self)
        save_as_action.setShortcut("Ctrl+Shift+S")
        save_as_action.triggered.connect(self.save_file_as)

        file_menu.addAction(open_action)
        file_menu.addAction(save_action)
        file_menu.addAction(save_as_action)

        task_menu = self.menuBar().addMenu("Task")

        task_list_action = QAction("List", self)
        task_list_action.triggered.connect(self.task_list)

        task_run_action = QAction("Run", self)
        task_run_action.triggered.connect(self.task_run)

        task_cancel_action = QAction("Cancel", self)
        task_cancel_action.triggered.connect(self.task_cancel)

        task_menu.addAction(task_list_action)
        task_menu.addAction(task_run_action)
        task_menu.addAction(task_cancel_action)

        workflow_menu = self.menuBar().addMenu("Workflow")

        workflow_list_action = QAction("List", self)
        workflow_list_action.triggered.connect(self.workflow_list)

        workflow_run_action = QAction("Run", self)
        workflow_run_action.triggered.connect(self.workflow_run)

        workflow_cancel_action = QAction("Cancel", self)
        workflow_cancel_action.triggered.connect(self.workflow_cancel)

        workflow_menu.addAction(workflow_list_action)
        workflow_menu.addAction(workflow_run_action)
        workflow_menu.addAction(workflow_cancel_action)

        builder_menu = self.menuBar().addMenu("Task Builder")

        builder_actions = [
            ("Show state", Actions.GET_STATE),
            ("Send message", Actions.MESSAGE),
            ("Add item", Actions.ADD_ITEM),
            ("Select item", Actions.SELECT_ITEM),
            ("Approve item", Actions.APPROVE_ITEM),
            ("Approve section", Actions.APPROVE_SECTION),
            ("Delete item", Actions.DELETE_ITEM),
            ("Save", Actions.SAVE),
        ]

        for label, action in builder_actions:
            menu_action = QAction(label, self)
            menu_action.triggered.connect(lambda checked=False, value=action: self.builder_action(value))
            builder_menu.addAction(menu_action)

    def connect_signals(self) -> None:
        self.file_tree.file_selected.connect(self.open_file)
        self.editor.file_changed.connect(self.on_file_changed)
        self.editor.modification_changed.connect(self.on_modification_changed)

        self.ipc_client.event_received.connect(self.on_ipc_event)
        self.ipc_client.completed.connect(self.on_ipc_completed)
        self.ipc_client.failed.connect(self.on_ipc_failed)

    def create_request(
        self,
        *,
        actor: str,
        action: str,
        args: dict | None = None,
    ) -> dict:
        return {
            "request_id": str(uuid.uuid4()),
            "actor": actor,
            "action": action,
            "root": str(self.file_tree.root),
            "args": args or {},
        }

    def send_request(self, request: dict) -> None:
        self.ipc_client.send(request)

    def on_ipc_event(self, data: object) -> None:
        self.terminal.append_output(data)

    def on_ipc_completed(self, data: object) -> None:
        self.terminal.append_output(data)

    def on_ipc_failed(self, message: str) -> None:
        QMessageBox.critical(self, "IPC Error", message)

    def task_list(self) -> None:
        request = self.create_request(
            actor=Actors.TASK,
            action=Actions.LIST,
        )
        self.send_request(request)

    def task_run(self) -> None:
        task_id, accepted = QInputDialog.getText(
            self,
            "Run task",
            "Task ID:",
        )

        if not accepted or not task_id.strip():
            return

        request = self.create_request(
            actor=Actors.TASK,
            action=Actions.RUN,
            args={"task_id": task_id.strip()},
        )
        self.send_request(request)

    def task_cancel(self) -> None:
        task_id, accepted = QInputDialog.getText(
            self,
            "Cancel task",
            "Task ID:",
        )

        if not accepted or not task_id.strip():
            return

        request = self.create_request(
            actor=Actors.TASK,
            action=Actions.CANCEL,
            args={"task_id": task_id.strip()},
        )
        self.send_request(request)

    def workflow_list(self) -> None:
        request = self.create_request(
            actor=Actors.WORKFLOW,
            action=Actions.LIST,
        )
        self.send_request(request)

    def workflow_run(self) -> None:
        workflow_id, accepted = QInputDialog.getText(
            self,
            "Run workflow",
            "Workflow ID:",
        )

        if not accepted or not workflow_id.strip():
            return

        request = self.create_request(
            actor=Actors.WORKFLOW,
            action=Actions.RUN,
            args={"workflow_id": workflow_id.strip()},
        )
        self.send_request(request)

    def workflow_cancel(self) -> None:
        workflow_id, accepted = QInputDialog.getText(
            self,
            "Cancel workflow",
            "Workflow ID:",
        )

        if not accepted or not workflow_id.strip():
            return

        request = self.create_request(
            actor=Actors.WORKFLOW,
            action=Actions.CANCEL,
            args={"workflow_id": workflow_id.strip()},
        )
        self.send_request(request)

    def builder_action(self, action: str) -> None:
        task_id, accepted = QInputDialog.getText(
            self,
            "Task Builder",
            "Task ID:",
        )

        if not accepted or not task_id.strip():
            return

        args = {"task_id": task_id.strip()}

        match action:
            case Actions.GET_STATE:
                pass

            case Actions.MESSAGE:
                section, accepted = QInputDialog.getText(
                    self,
                    "Send message",
                    "Section:",
                )
                if not accepted:
                    return

                message, accepted = QInputDialog.getMultiLineText(
                    self,
                    "Send message",
                    "Message:",
                )
                if not accepted:
                    return

                args["section"] = section.strip()
                args["message"] = message

            case Actions.ADD_ITEM:
                section, accepted = QInputDialog.getText(
                    self,
                    "Add item",
                    "Section:",
                )
                if not accepted:
                    return

                item_json, accepted = QInputDialog.getMultiLineText(
                    self,
                    "Add item",
                    "Item JSON:",
                )
                if not accepted:
                    return

                try:
                    item = json.loads(item_json)
                except json.JSONDecodeError as error:
                    QMessageBox.warning(
                        self,
                        "Invalid JSON",
                        str(error),
                    )
                    return

                args["section"] = section.strip()
                args["item"] = item

            case Actions.SELECT_ITEM | Actions.APPROVE_ITEM | Actions.DELETE_ITEM:
                section, accepted = QInputDialog.getText(
                    self,
                    "Task Builder",
                    "Section:",
                )
                if not accepted:
                    return

                item_id, accepted = QInputDialog.getText(
                    self,
                    "Task Builder",
                    "Item ID:",
                )
                if not accepted:
                    return

                args["section"] = section.strip()
                args["item_id"] = item_id.strip()

            case Actions.APPROVE_SECTION:
                section, accepted = QInputDialog.getText(
                    self,
                    "Approve section",
                    "Section:",
                )
                if not accepted:
                    return

                args["section"] = section.strip()

            case Actions.SAVE:
                data_json, accepted = QInputDialog.getMultiLineText(
                    self,
                    "Save task",
                    "Task data JSON:",
                )
                if not accepted:
                    return

                try:
                    args["data"] = json.loads(data_json)
                except json.JSONDecodeError as error:
                    QMessageBox.warning(
                        self,
                        "Invalid JSON",
                        str(error),
                    )
                    return

            case _:
                QMessageBox.warning(
                    self,
                    "Task Builder",
                    f"Unknown action: {action}",
                )
                return

        request = self.create_request(
            actor=Actors.BUILDER,
            action=action,
            args=args,
        )
        self.send_request(request)

    def open_file(self, path: Path) -> None:
        if not self.confirm_discard_changes():
            return

        try:
            self.editor.open_file(path)
        except OSError as error:
            QMessageBox.critical(self, "Open file", str(error))

    def open_file_dialog(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Open file",
            str(self.file_tree.root),
        )

        if path:
            self.open_file(Path(path))

    def save_file(self) -> None:
        if self.editor.current_file is None:
            self.save_file_as()
            return

        try:
            self.editor.save_file()
        except OSError as error:
            QMessageBox.critical(self, "Save file", str(error))

    def save_file_as(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save file",
            str(self.file_tree.root),
        )

        if not path:
            return

        try:
            self.editor.save_file(Path(path))
        except OSError as error:
            QMessageBox.critical(self, "Save file", str(error))

    def confirm_discard_changes(self) -> bool:
        if not self.editor.is_modified():
            return True

        result = QMessageBox.question(
            self,
            "Unsaved changes",
            "Save changes before continuing?",
            (QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel),
            QMessageBox.StandardButton.Save,
        )

        match result:
            case QMessageBox.StandardButton.Save:
                self.save_file()
                return not self.editor.is_modified()

            case QMessageBox.StandardButton.Discard:
                return True

            case _:
                return False

    def on_file_changed(self, path: Path) -> None:
        self.update_window_title()

    def on_modification_changed(self, modified: bool) -> None:
        self.update_window_title()

    def update_window_title(self) -> None:
        if self.editor.current_file is None:
            title = "SDDMA IDE"
        else:
            title = f"{self.editor.current_file.name} - SDDMA IDE"

        if self.editor.is_modified():
            title = f"*{title}"

        self.setWindowTitle(title)

    @override
    def closeEvent(self, event: QCloseEvent) -> None:
        if self.confirm_discard_changes():
            event.accept()
        else:
            event.ignore()
