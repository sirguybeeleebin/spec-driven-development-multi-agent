from __future__ import annotations

import json
from pathlib import Path

import aiofiles


class SpecificationRepository:
    def __init__(self, root: Path) -> None:
        self.root = root / "data" / "specifications"

    async def list(self) -> list[dict]:
        self.root.mkdir(parents=True, exist_ok=True)

        specifications = []

        for path in sorted(self.root.glob("*.json")):
            async with aiofiles.open(path, encoding="utf-8") as file:
                specifications.append(json.loads(await file.read()))

        return specifications

    async def get(self, specification_id: str) -> dict:
        path = self.root / f"{specification_id}.json"

        if not path.is_file():
            raise ValueError(
                f"Specification not found: {specification_id}",
            )

        async with aiofiles.open(path, encoding="utf-8") as file:
            return json.loads(await file.read())

    async def save(
        self,
        specification_id: str,
        specification: dict,
    ) -> None:
        self.root.mkdir(parents=True, exist_ok=True)

        path = self.root / f"{specification_id}.json"
        temporary_path = path.with_suffix(".tmp")

        async with aiofiles.open(
            temporary_path,
            "w",
            encoding="utf-8",
        ) as file:
            await file.write(
                json.dumps(
                    specification,
                    ensure_ascii=False,
                    indent=2,
                ),
            )

        temporary_path.replace(path)

    async def delete(self, specification_id: str) -> None:
        path = self.root / f"{specification_id}.json"

        if not path.is_file():
            raise ValueError(
                f"Specification not found: {specification_id}",
            )

        path.unlink()
