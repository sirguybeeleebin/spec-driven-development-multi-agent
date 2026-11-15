from __future__ import annotations

import re
from pathlib import Path

import yaml


class SkillRepository:
    _FRONTMATTER = re.compile(
        r"\A---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|$)",
        re.DOTALL,
    )

    def __init__(self, root: Path) -> None:
        self.path = (root / "skills").resolve()

    def list(self) -> list[dict]:
        if not self.path.exists():
            return []

        skills = []

        for skill_file in sorted(self.path.glob("*/SKILL.md")):
            raw_content = skill_file.read_text(encoding="utf-8")
            match = self._FRONTMATTER.match(raw_content)

            if match is None:
                raise ValueError(f"Skill '{skill_file.parent.name}' has no YAML frontmatter")

            metadata = yaml.safe_load(match.group(1)) or {}

            if not isinstance(metadata, dict):
                raise ValueError(f"Skill '{skill_file.parent.name}' frontmatter must be a mapping")

            skills.append(
                {
                    "name": metadata.get("name", skill_file.parent.name),
                    "description": metadata.get("description", ""),
                }
            )

        return skills

    def read(self, name: str) -> str:
        skill_path = (self.path / name).resolve()

        if not skill_path.is_relative_to(self.path):
            raise ValueError("Skill path must be inside skills directory")

        skill_file = skill_path / "SKILL.md"

        return skill_file.read_text(encoding="utf-8")
