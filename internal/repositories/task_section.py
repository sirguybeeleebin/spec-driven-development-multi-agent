from __future__ import annotations

import asyncio
import json
from pathlib import Path


class TaskSectionRepository:
    def __init__(self, *, root: Path) -> None:
        self._root = root / "task_sections"
        self._root.mkdir(parents=True, exist_ok=True)

        self._read_lock = asyncio.Lock()
        self._write_lock = asyncio.Lock()

    async def get(
        self,
        task_id: str,
        section: str,
    ) -> dict | None:
        async with self._read_lock:
            async with self._write_lock:
                path = self._root / task_id / f"{section}.json"

                if not path.exists():
                    return None

                return json.loads(path.read_text(encoding="utf-8"))

    async def save(
        self,
        task_id: str,
        section: str,
        data: dict,
    ) -> None:
        async with self._write_lock:
            path = self._root / task_id / f"{section}.json"
            path.parent.mkdir(parents=True, exist_ok=True)

            temporary_path = path.with_suffix(".tmp")
            temporary_path.write_text(
                json.dumps(data, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            temporary_path.replace(path)
