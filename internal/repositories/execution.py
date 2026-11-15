from __future__ import annotations

import asyncio
import json
from pathlib import Path


class ExecutionRepository:
    def __init__(self, root: Path) -> None:
        self.path = root / "executions"

    async def list(self) -> list[dict]:
        if not self.path.exists():
            return []

        return await asyncio.gather(
            *(self.get(path.stem) for path in sorted(self.path.glob("*.json"))),
        )

    async def get(self, execution_id: str) -> dict:
        path = self.path / f"{execution_id}.json"

        return json.loads(
            path.read_text(encoding="utf-8"),
        )

    async def save(self, execution_id: str, data: dict) -> None:
        self.path.mkdir(
            parents=True,
            exist_ok=True,
        )

        path = self.path / f"{execution_id}.json"

        path.write_text(
            json.dumps(
                data,
                ensure_ascii=False,
                indent=4,
            ),
            encoding="utf-8",
        )
