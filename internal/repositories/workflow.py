from __future__ import annotations

import asyncio
from pathlib import Path


class WorkflowRepository:
    def __init__(self, root: Path) -> None:
        self.root = root
        self._root = root / "workflows"
        self._root.mkdir(parents=True, exist_ok=True)

        self._read_lock = asyncio.Lock()
        self._write_lock = asyncio.Lock()

    async def get(self, workflow_id: str) -> str | None:
        async with self._read_lock:
            async with self._write_lock:
                path = self._root / f"{workflow_id}.md"

                if not path.exists():
                    return None

                return path.read_text(encoding="utf-8")

    async def list(self) -> list[dict]:
        async with self._read_lock:
            async with self._write_lock:
                return [
                    {
                        "id": path.stem,
                        "content": path.read_text(encoding="utf-8"),
                    }
                    for path in sorted(self._root.glob("*.md"))
                ]

    async def save(self, workflow_id: str, content: str) -> Path:
        async with self._write_lock:
            path = self._root / f"{workflow_id}.md"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
            return path
