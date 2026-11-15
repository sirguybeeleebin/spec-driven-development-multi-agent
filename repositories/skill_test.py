import asyncio
from pathlib import Path

import pytest

from repositories.skill import SkillRepository


def test_init_sets_root(tmp_path: Path) -> None:
    repository = SkillRepository(tmp_path)

    assert repository.root == tmp_path / "skills"


def test_list_creates_skills_directory(tmp_path: Path) -> None:
    repository = SkillRepository(tmp_path)

    assert asyncio.run(repository.list()) == []
    assert repository.root.is_dir()


def test_list_returns_skills(tmp_path: Path) -> None:
    skills = tmp_path / "skills"
    (skills / "python").mkdir(parents=True)
    (skills / "testing").mkdir()

    (skills / "python" / "SKILL.md").write_text(
        """\
---
name: python
description: Python development
---
Python skill instructions.
""",
        encoding="utf-8",
    )
    (skills / "testing" / "SKILL.md").write_text(
        """\
---
name: testing
description: Writing tests
---
Testing skill instructions.
""",
        encoding="utf-8",
    )

    repository = SkillRepository(tmp_path)

    assert asyncio.run(repository.list()) == [
        {
            "name": "python",
            "description": "Python development",
        },
        {
            "name": "testing",
            "description": "Writing tests",
        },
    ]


def test_list_returns_skills_in_sorted_path_order(
    tmp_path: Path,
) -> None:
    skills = tmp_path / "skills"

    for directory, name in [
        ("zebra", "zebra-skill"),
        ("alpha", "alpha-skill"),
        ("middle", "middle-skill"),
    ]:
        skill_directory = skills / directory
        skill_directory.mkdir(parents=True)
        (skill_directory / "SKILL.md").write_text(
            f"---\nname: {name}\ndescription: {name} description\n---\n{name} instructions.",
            encoding="utf-8",
        )

    repository = SkillRepository(tmp_path)

    assert asyncio.run(repository.list()) == [
        {
            "name": "alpha-skill",
            "description": "alpha-skill description",
        },
        {
            "name": "middle-skill",
            "description": "middle-skill description",
        },
        {
            "name": "zebra-skill",
            "description": "zebra-skill description",
        },
    ]


@pytest.mark.parametrize(
    "content",
    [
        "",
        "No frontmatter",
        "---\nname: python\ndescription: Python\n",
        "Invalid prefix\n---\nname: python\ndescription: Python\n---\nContent",
    ],
)
def test_list_skips_invalid_frontmatter(
    tmp_path: Path,
    content: str,
) -> None:
    skill_directory = tmp_path / "skills" / "python"
    skill_directory.mkdir(parents=True)
    (skill_directory / "SKILL.md").write_text(
        content,
        encoding="utf-8",
    )

    repository = SkillRepository(tmp_path)

    assert asyncio.run(repository.list()) == []


@pytest.mark.parametrize(
    "metadata",
    [
        "[]",
        "null",
        "name: python",
        "description: Python development",
        "name: ''\ndescription: Python development",
        "name: python\ndescription: ''",
        "name: 123\ndescription: Python development",
        "name: python\ndescription: 123",
    ],
)
def test_list_skips_invalid_metadata(
    tmp_path: Path,
    metadata: str,
) -> None:
    skill_directory = tmp_path / "skills" / "python"
    skill_directory.mkdir(parents=True)
    (skill_directory / "SKILL.md").write_text(
        f"---\n{metadata}\n---\nPython instructions.",
        encoding="utf-8",
    )

    repository = SkillRepository(tmp_path)

    assert asyncio.run(repository.list()) == []


def test_list_strips_name_and_description(
    tmp_path: Path,
) -> None:
    skill_directory = tmp_path / "skills" / "python"
    skill_directory.mkdir(parents=True)
    (skill_directory / "SKILL.md").write_text(
        """\
---
name: "  python  "
description: "  Python development  "
---
Instructions.
""",
        encoding="utf-8",
    )

    repository = SkillRepository(tmp_path)

    assert asyncio.run(repository.list()) == [
        {
            "name": "python",
            "description": "Python development",
        },
    ]


def test_list_ignores_files_without_skill_md(
    tmp_path: Path,
) -> None:
    skill_directory = tmp_path / "skills" / "python"
    skill_directory.mkdir(parents=True)
    (skill_directory / "README.md").write_text(
        "Not a skill.",
        encoding="utf-8",
    )

    repository = SkillRepository(tmp_path)

    assert asyncio.run(repository.list()) == []


def test_get_returns_skill(tmp_path: Path) -> None:
    skill_directory = tmp_path / "skills" / "python"
    skill_directory.mkdir(parents=True)
    (skill_directory / "SKILL.md").write_text(
        """\
---
name: python
description: Python development
---
Python skill instructions.

Additional instructions.
""",
        encoding="utf-8",
    )

    repository = SkillRepository(tmp_path)

    assert asyncio.run(repository.get("python")) == {
        "name": "python",
        "description": "Python development",
        "content": ("Python skill instructions.\n\nAdditional instructions.\n"),
    }


def test_get_returns_none_when_skill_does_not_exist(
    tmp_path: Path,
) -> None:
    repository = SkillRepository(tmp_path)

    assert asyncio.run(repository.get("python")) is None


def test_get_returns_none_for_invalid_frontmatter(
    tmp_path: Path,
) -> None:
    skill_directory = tmp_path / "skills" / "python"
    skill_directory.mkdir(parents=True)
    (skill_directory / "SKILL.md").write_text(
        "Invalid prefix\n---\nname: python\ndescription: Python\n---\nContent",
        encoding="utf-8",
    )

    repository = SkillRepository(tmp_path)

    assert asyncio.run(repository.get("python")) is None


def test_get_returns_none_for_invalid_metadata(
    tmp_path: Path,
) -> None:
    skill_directory = tmp_path / "skills" / "python"
    skill_directory.mkdir(parents=True)
    (skill_directory / "SKILL.md").write_text(
        "---\nname: python\ndescription: ''\n---\nContent",
        encoding="utf-8",
    )

    repository = SkillRepository(tmp_path)

    assert asyncio.run(repository.get("python")) is None


def test_get_returns_none_when_name_does_not_match(
    tmp_path: Path,
) -> None:
    skill_directory = tmp_path / "skills" / "python"
    skill_directory.mkdir(parents=True)
    (skill_directory / "SKILL.md").write_text(
        "---\nname: python\ndescription: Python development\n---\nContent",
        encoding="utf-8",
    )

    repository = SkillRepository(tmp_path)

    assert asyncio.run(repository.get("other")) is None


def test_get_returns_first_matching_skill(
    tmp_path: Path,
) -> None:
    skills = tmp_path / "skills"

    for directory, content in [
        ("alpha", "First skill content."),
        ("beta", "Second skill content."),
    ]:
        skill_directory = skills / directory
        skill_directory.mkdir(parents=True)
        (skill_directory / "SKILL.md").write_text(
            f"---\nname: shared\ndescription: Shared skill\n---\n{content}",
            encoding="utf-8",
        )

    repository = SkillRepository(tmp_path)

    assert asyncio.run(repository.get("shared")) == {
        "name": "shared",
        "description": "Shared skill",
        "content": "First skill content.",
    }


def test_get_preserves_content_and_removes_leading_newlines(
    tmp_path: Path,
) -> None:
    skill_directory = tmp_path / "skills" / "python"
    skill_directory.mkdir(parents=True)
    (skill_directory / "SKILL.md").write_text(
        """\
---
name: python
description: Python development
---


# Python

    Preserve indentation.
""",
        encoding="utf-8",
    )

    repository = SkillRepository(tmp_path)

    result = asyncio.run(repository.get("python"))

    assert result is not None
    assert result["content"] == ("# Python\n\n    Preserve indentation.\n")


def test_get_returns_empty_content(tmp_path: Path) -> None:
    skill_directory = tmp_path / "skills" / "python"
    skill_directory.mkdir(parents=True)
    (skill_directory / "SKILL.md").write_text(
        "---\nname: python\ndescription: Python development\n---",
        encoding="utf-8",
    )

    repository = SkillRepository(tmp_path)

    assert asyncio.run(repository.get("python")) == {
        "name": "python",
        "description": "Python development",
        "content": "",
    }
