from __future__ import annotations

from pathlib import Path

import pytest

from internal.repositories.skill import SkillRepository


@pytest.fixture
def repository(tmp_path: Path) -> SkillRepository:
    return SkillRepository(tmp_path)


def create_skill(
    root: Path,
    directory: str,
    name: str,
    description: str,
    content: str,
) -> None:
    path = root / directory / "SKILL.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f"---\nname: {name}\ndescription: {description}\n---\n{content}",
        encoding="utf-8",
    )


class TestSkillRepositoryList:
    @pytest.mark.asyncio
    async def test_returns_skills(self, repository: SkillRepository) -> None:
        create_skill(
            repository.root,
            "fastapi",
            "fastapi-app-assembly",
            "Assemble a FastAPI application.",
            "# FastAPI",
        )
        create_skill(
            repository.root,
            "pytest",
            "pytest-testing",
            "Write pytest tests.",
            "# Pytest",
        )

        result = await repository.list()

        assert result == [
            {
                "name": "fastapi-app-assembly",
                "description": "Assemble a FastAPI application.",
            },
            {
                "name": "pytest-testing",
                "description": "Write pytest tests.",
            },
        ]

    @pytest.mark.asyncio
    async def test_returns_empty_list_when_directory_is_empty(
        self,
        repository: SkillRepository,
    ) -> None:
        assert await repository.list() == []

    @pytest.mark.asyncio
    async def test_skips_invalid_frontmatter(
        self,
        repository: SkillRepository,
    ) -> None:
        path = repository.root / "invalid" / "SKILL.md"
        path.parent.mkdir(parents=True)
        path.write_text(
            "---\nname: missing-description\n---\nContent.",
            encoding="utf-8",
        )

        assert await repository.list() == []


class TestSkillRepositoryGet:
    @pytest.mark.asyncio
    async def test_returns_skill_with_content(
        self,
        repository: SkillRepository,
    ) -> None:
        content = "# FastAPI Application Assembly\n\nCreate an application."

        create_skill(
            repository.root,
            "fastapi",
            "fastapi-app-assembly",
            "Assemble a FastAPI application.",
            content,
        )

        result = await repository.get("fastapi-app-assembly")

        assert result == {
            "name": "fastapi-app-assembly",
            "description": "Assemble a FastAPI application.",
            "content": content,
        }

    @pytest.mark.asyncio
    async def test_returns_none_when_skill_does_not_exist(
        self,
        repository: SkillRepository,
    ) -> None:
        result = await repository.get("missing-skill")

        assert result is None

    @pytest.mark.asyncio
    async def test_skips_invalid_skill_and_finds_valid_one(
        self,
        repository: SkillRepository,
    ) -> None:
        invalid_path = repository.root / "invalid" / "SKILL.md"
        invalid_path.parent.mkdir(parents=True)
        invalid_path.write_text(
            "# Invalid skill",
            encoding="utf-8",
        )

        create_skill(
            repository.root,
            "valid",
            "valid-skill",
            "Valid skill description.",
            "# Valid skill",
        )

        result = await repository.get("valid-skill")

        assert result == {
            "name": "valid-skill",
            "description": "Valid skill description.",
            "content": "# Valid skill",
        }

    @pytest.mark.asyncio
    async def test_returns_none_when_only_invalid_skills_exist(
        self,
        repository: SkillRepository,
    ) -> None:
        path = repository.root / "invalid" / "SKILL.md"
        path.parent.mkdir(parents=True)
        path.write_text(
            "# Invalid skill",
            encoding="utf-8",
        )

        result = await repository.get("missing-skill")

        assert result is None
