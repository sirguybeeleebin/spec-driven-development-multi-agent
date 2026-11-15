from __future__ import annotations

from pathlib import Path

import aiofiles
import yaml


class SkillRepository:
    def __init__(self, root: Path) -> None:
        self.root = root / "skills"

    async def list(self) -> list[dict[str, str]]:
        self.root.mkdir(parents=True, exist_ok=True)

        skills = []

        for path in sorted(self.root.glob("*/SKILL.md")):
            async with aiofiles.open(path, encoding="utf-8") as file:
                content = await file.read()

            parts = content.split("---", maxsplit=2)

            if len(parts) != 3 or parts[0].strip():
                continue

            metadata = yaml.safe_load(parts[1])

            if not isinstance(metadata, dict):
                continue

            name = metadata.get("name")
            description = metadata.get("description")

            if (
                not isinstance(name, str)
                or not name.strip()
                or not isinstance(description, str)
                or not description.strip()
            ):
                continue

            skills.append(
                {
                    "name": name.strip(),
                    "description": description.strip(),
                },
            )

        return skills

    async def get(self, name: str) -> dict[str, str] | None:
        for path in sorted(self.root.glob("*/SKILL.md")):
            async with aiofiles.open(path, encoding="utf-8") as file:
                content = await file.read()

            parts = content.split("---", maxsplit=2)

            if len(parts) != 3 or parts[0].strip():
                continue

            metadata = yaml.safe_load(parts[1])

            if not isinstance(metadata, dict):
                continue

            skill_name = metadata.get("name")
            description = metadata.get("description")

            if (
                not isinstance(skill_name, str)
                or not skill_name.strip()
                or not isinstance(description, str)
                or not description.strip()
            ):
                continue

            if skill_name.strip() == name:
                return {
                    "name": skill_name.strip(),
                    "description": description.strip(),
                    "content": parts[2].lstrip("\n"),
                }

        return None
