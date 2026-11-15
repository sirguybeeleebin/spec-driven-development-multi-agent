from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication

from internal.ide import (
    IDE,
    CodeEditor,
    FileTree,
    IPCClient,
    Terminal,
)


def parse_ide_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--root",
        type=Path,
        default=Path.cwd(),
    )
    parser.add_argument(
        "--socket-path",
        type=Path,
        default=Path(".sddma.sock"),
    )

    return parser.parse_args()


def run_ide(
    root: Path,
    socket_path: Path,
) -> int:
    app = QApplication(sys.argv)

    root = root.resolve()
    socket_path = socket_path.resolve()

    ide = IDE(
        file_tree=FileTree(root=root),
        editor=CodeEditor(),
        terminal=Terminal(root=root),
        ipc_client=IPCClient(socket_path=socket_path),
    )

    ide.show()

    return app.exec()
