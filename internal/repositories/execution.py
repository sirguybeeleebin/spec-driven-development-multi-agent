from __future__ import annotations

import asyncio
import json
from pathlib import Path


class ExecutionRepository:
    def __init__(self, root: Path) -> None:
        self.root = root
        self._root = root / "data" / "executions"
        self._root.mkdir(parents=True, exist_ok=True)

        self._read_lock = asyncio.Lock()
        self._write_lock = asyncio.Lock()

    async def create(self, execution: dict) -> None:
        execution_id = execution["id"]

        async with self._write_lock:
            path = self._root / f"{execution_id}.json"

            if path.exists():
                raise ValueError(
                    f"Execution already exists: {execution_id}",
                )

            temporary_path = path.with_suffix(".tmp")
            temporary_path.write_text(
                json.dumps(execution, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            temporary_path.replace(path)

    async def get(self, execution_id: str) -> dict | None:
        async with self._read_lock:
            async with self._write_lock:
                path = self._root / f"{execution_id}.json"

                if not path.exists():
                    return None

                return json.loads(path.read_text(encoding="utf-8"))

    async def list(self) -> list[dict]:
        async with self._read_lock:
            async with self._write_lock:
                return [json.loads(path.read_text(encoding="utf-8")) for path in sorted(self._root.glob("*.json"))]

    async def save(self, execution: dict) -> None:
        execution_id = execution["id"]

        async with self._write_lock:
            path = self._root / f"{execution_id}.json"

            temporary_path = path.with_suffix(".tmp")
            temporary_path.write_text(
                json.dumps(execution, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            temporary_path.replace(path)
