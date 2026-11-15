from __future__ import annotations

import json
from pathlib import Path


class WorkspaceGuardrail:
    PROTECTED_PATHS = {
        "AGENT.md",
        "AGENT.yaml",
        "tasks",
        "workflows",
        "skills",
    }

    def __init__(self, *, root: Path) -> None:
        self._root = root.resolve()

    def check(self, tool_call: dict) -> None:
        arguments = json.loads(tool_call.get("function", {}).get("arguments", "{}"))

        path = arguments.get("path")
        command = arguments.get("command")

        if isinstance(command, str):
            for protected in self.PROTECTED_PATHS:
                if protected in command:
                    raise ValueError("Workspace operation rejected: protected path")

        if not isinstance(path, str):
            return

        target = Path(path)

        if not target.is_absolute():
            target = self._root / target

        target = target.resolve()

        try:
            relative_path = target.relative_to(self._root)
        except ValueError as exc:
            raise ValueError(f"Workspace operation rejected: '{path}' is outside workspace") from exc

        if any(part in self.PROTECTED_PATHS for part in relative_path.parts):
            raise ValueError(f"Workspace operation rejected: '{path}' is protected")
