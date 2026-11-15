from __future__ import annotations

from pathlib import Path


class ConstitutionRepository:
    def __init__(self, root: Path) -> None:
        self.path = root / "AGENT.md"

    async def get(self) -> str:
        return self.path.read_text(encoding="utf-8")
