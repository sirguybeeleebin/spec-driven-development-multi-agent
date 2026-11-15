import re
from pathlib import Path


class SkillRepository:
    _FRONTMATTER = re.compile(
        r"\A---[ \t]*\n(.*?)\n---[ \t]*\n",
        re.DOTALL,
    )
    _NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
    _KEY = re.compile(r"[a-zA-Z][a-zA-Z0-9_-]*")

    _MAX_NAME_LENGTH = 64
    _MAX_DESCRIPTION_LENGTH = 1024

    def __init__(self, *, root: Path) -> None:
        self._root = root

    async def load(self, name: str) -> dict[str, str | list]:
        path = self._root / "skills" / name / "SKILL.md"
        text = path.read_text(encoding="utf-8")

        frontmatter = self._FRONTMATTER.match(text)

        if frontmatter is None:
            raise ValueError("Skill: missing frontmatter block")

        metadata: dict[str, str] = {}
        current_key: str | None = None
        current_lines: list[str] = []

        for raw_line in frontmatter.group(1).splitlines():
            if not raw_line.strip():
                continue

            if raw_line[0] not in (" ", "\t") and ":" in raw_line:
                if current_key is not None:
                    metadata[current_key] = " ".join(current_lines).strip()

                key, _, value = raw_line.partition(":")
                key = key.strip()

                if not self._KEY.fullmatch(key):
                    raise ValueError(f"Skill: invalid frontmatter key: {key}")

                if key in metadata or key == current_key:
                    raise ValueError(f"Skill: duplicate frontmatter key: {key}")

                current_key = key
                current_lines = [value.strip()]

            elif current_key is not None and raw_line.startswith((" ", "\t")):
                current_lines.append(raw_line.strip())

            else:
                raise ValueError(f"Skill: invalid frontmatter line: {raw_line}")

        if current_key is not None:
            metadata[current_key] = " ".join(current_lines).strip()

        for key in ("name", "description"):
            if key not in metadata or not metadata[key]:
                raise ValueError(f"Skill: missing or empty '{key}'")

        skill_name = metadata["name"]
        description = metadata["description"]

        if len(skill_name) > self._MAX_NAME_LENGTH or not self._NAME.fullmatch(skill_name):
            raise ValueError("Skill: invalid name format")

        if len(description) > self._MAX_DESCRIPTION_LENGTH:
            raise ValueError("Skill: description exceeds 1024 characters")

        content = text[frontmatter.end() :].strip()

        if not content:
            raise ValueError("Skill: content cannot be empty")

        return {
            "name": skill_name,
            "description": description,
            "content": content,
            "scripts": [],
            "references": [],
            "assets": [],
        }

    async def list(self) -> list[dict[str, str]]:
        skills = []

        for path in sorted((self._root / "skills").glob("*/SKILL.md")):
            skill = await self.load(path.parent.name)
            skills.append(
                {
                    "name": skill["name"],
                    "description": skill["description"],
                }
            )

        return skills
