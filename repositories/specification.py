from __future__ import annotations

import json
from pathlib import Path

import aiofiles


class SpecificationRepository:
    def __init__(self, root: Path) -> None:
        self.root = root / "data" / "specifications"

    async def get(self, specification_id: str) -> dict | None:
        path = self.root / f"{specification_id}.json"

        if not path.is_file():
            return None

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
