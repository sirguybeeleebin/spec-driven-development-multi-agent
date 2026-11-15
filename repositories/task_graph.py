from __future__ import annotations

from pathlib import Path

import aiofiles


class TaskGraphRepository:
    def __init__(self, root: Path) -> None:
        self.root = root / "data" / "pipelines"

    async def list(self) -> list[dict[str, str]]:
        self.root.mkdir(parents=True, exist_ok=True)

        workflows = []

        for path in sorted(self.root.glob("*.md")):
            async with aiofiles.open(path, encoding="utf-8") as file:
                workflows.append(
                    {
                        "id": path.stem,
                        "markdown": await file.read(),
                    },
                )

        return workflows

    async def get(self, workflow_id: str) -> dict[str, str]:
        path = self.root / f"{workflow_id}.md"

        if not path.is_file():
            raise ValueError(f"Workflow not found: {workflow_id}")

        async with aiofiles.open(path, encoding="utf-8") as file:
            return {
                "id": workflow_id,
                "markdown": await file.read(),
            }

    async def save(self, workflow_id: str, data: str) -> None:
        self.root.mkdir(parents=True, exist_ok=True)

        path = self.root / f"{workflow_id}.md"
        temporary_path = path.with_suffix(".tmp")

        async with aiofiles.open(
            temporary_path,
            "w",
            encoding="utf-8",
        ) as file:
            await file.write(data)

        temporary_path.replace(path)
