from __future__ import annotations

import sys
from pathlib import Path

import internal.apps.ide as ide_app


def test_parse_ide_args_defaults(monkeypatch) -> None:
    monkeypatch.setattr(sys, "argv", ["ide"])

    args = ide_app.parse_ide_args()

    assert args.root == Path.cwd()
    assert args.socket_path == Path(".sddma.sock")


def test_parse_ide_args_custom_paths(
    monkeypatch,
    tmp_path: Path,
) -> None:
    root = tmp_path / "project"
    socket_path = tmp_path / "server.sock"

    monkeypatch.setattr(
        sys,
        "argv",
        [
            "ide",
            "--root",
            str(root),
            "--socket-path",
            str(socket_path),
        ],
    )

    args = ide_app.parse_ide_args()

    assert args.root == root
    assert args.socket_path == socket_path


def test_run_ide(
    monkeypatch,
    tmp_path: Path,
) -> None:
    root = tmp_path / "project"
    socket_path = tmp_path / "server.sock"

    instances = {}

    class FakeApplication:
        def __init__(self, argv: list[str]) -> None:
            instances["app_argv"] = argv

        def exec(self) -> int:
            instances["event_loop_started"] = True
            return 17

    class FakeFileTree:
        def __init__(self, *, root: Path) -> None:
            instances["file_tree_root"] = root

    class FakeEditor:
        def __init__(self) -> None:
            instances["editor_created"] = True

    class FakeTerminal:
        def __init__(self, *, root: Path) -> None:
            instances["terminal_root"] = root

    class FakeIPCClient:
        def __init__(self, *, socket_path: Path) -> None:
            instances["socket_path"] = socket_path

    class FakeIDE:
        def __init__(
            self,
            *,
            file_tree: FakeFileTree,
            editor: FakeEditor,
            terminal: FakeTerminal,
            ipc_client: FakeIPCClient,
        ) -> None:
            instances["ide_dependencies"] = {
                "file_tree": file_tree,
                "editor": editor,
                "terminal": terminal,
                "ipc_client": ipc_client,
            }

        def show(self) -> None:
            instances["window_shown"] = True

    monkeypatch.setattr(ide_app, "QApplication", FakeApplication)
    monkeypatch.setattr(ide_app, "FileTree", FakeFileTree)
    monkeypatch.setattr(ide_app, "CodeEditor", FakeEditor)
    monkeypatch.setattr(ide_app, "Terminal", FakeTerminal)
    monkeypatch.setattr(ide_app, "IPCClient", FakeIPCClient)
    monkeypatch.setattr(ide_app, "IDE", FakeIDE)

    result = ide_app.run_ide(
        root=root,
        socket_path=socket_path,
    )

    assert result == 17
    assert instances["app_argv"] == sys.argv
    assert instances["file_tree_root"] == root.resolve()
    assert instances["terminal_root"] == root.resolve()
    assert instances["socket_path"] == socket_path.resolve()
    assert instances["editor_created"] is True
    assert instances["window_shown"] is True
    assert instances["event_loop_started"] is True

    dependencies = instances["ide_dependencies"]

    assert isinstance(dependencies["file_tree"], FakeFileTree)
    assert isinstance(dependencies["editor"], FakeEditor)
    assert isinstance(dependencies["terminal"], FakeTerminal)
    assert isinstance(dependencies["ipc_client"], FakeIPCClient)
