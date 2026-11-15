from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from internal.repositories.skill import SkillRepository


@pytest.fixture
def skills_root(tmp_path: Path) -> Path:
    return tmp_path / "skills"


@pytest.fixture
def repository(skills_root: Path) -> SkillRepository:
    return SkillRepository(skills_root)


def create_skill(
    root: Path,
    directory: str,
    content: str,
) -> Path:
    skill_dir = root / "skills" / directory
    skill_dir.mkdir(parents=True, exist_ok=True)

    skill_file = skill_dir / "SKILL.md"
    skill_file.write_text(content, encoding="utf-8")

    return skill_file


def test_list_returns_empty_when_directory_does_not_exist(
    repository: SkillRepository,
) -> None:
    assert repository.list() == []


def test_list_returns_skill_metadata(
    repository: SkillRepository,
    skills_root: Path,
) -> None:
    create_skill(
        skills_root,
        "python",
        """\
---
name: Python
description: Python development skill.
---

# Python

Skill content.
""",
    )

    assert repository.list() == [
        {
            "name": "Python",
            "description": "Python development skill.",
        }
    ]


def test_list_returns_multiple_skills_in_sorted_order(
    repository: SkillRepository,
    skills_root: Path,
) -> None:
    create_skill(
        skills_root,
        "testing",
        """\
---
name: Testing
description: Testing skill.
---
Content.
""",
    )
    create_skill(
        skills_root,
        "python",
        """\
---
name: Python
description: Python skill.
---
Content.
""",
    )

    assert repository.list() == [
        {
            "name": "Python",
            "description": "Python skill.",
        },
        {
            "name": "Testing",
            "description": "Testing skill.",
        },
    ]


def test_list_uses_directory_name_when_name_is_missing(
    repository: SkillRepository,
    skills_root: Path,
) -> None:
    create_skill(
        skills_root,
        "python",
        """\
---
description: Python development.
---
Content.
""",
    )

    assert repository.list() == [
        {
            "name": "python",
            "description": "Python development.",
        }
    ]


def test_list_uses_empty_description_when_missing(
    repository: SkillRepository,
    skills_root: Path,
) -> None:
    create_skill(
        skills_root,
        "python",
        """\
---
name: Python
---
Content.
""",
    )

    assert repository.list() == [
        {
            "name": "Python",
            "description": "",
        }
    ]


def test_list_uses_defaults_when_frontmatter_is_empty(
    repository: SkillRepository,
    skills_root: Path,
) -> None:
    create_skill(
        skills_root,
        "python",
        """\
---

---

# Python
""",
    )

    assert repository.list() == [
        {
            "name": "python",
            "description": "",
        }
    ]


def test_list_supports_multiline_yaml_frontmatter(
    repository: SkillRepository,
    skills_root: Path,
) -> None:
    create_skill(
        skills_root,
        "python",
        """\
---
name: Python
description: |
  Python development.
  Includes testing and tooling.
---
Content.
""",
    )

    assert repository.list() == [
        {
            "name": "Python",
            "description": ("Python development.\nIncludes testing and tooling."),
        }
    ]


def test_list_supports_windows_newlines(
    repository: SkillRepository,
    skills_root: Path,
) -> None:
    content = "---\r\nname: Python\r\ndescription: Python skill.\r\n---\r\nContent.\r\n"
    create_skill(skills_root, "python", content)

    assert repository.list() == [
        {
            "name": "Python",
            "description": "Python skill.",
        }
    ]


def test_list_raises_when_frontmatter_is_missing(
    repository: SkillRepository,
    skills_root: Path,
) -> None:
    create_skill(
        skills_root,
        "python",
        """\
# Python

No frontmatter.
""",
    )

    with pytest.raises(
        ValueError,
        match="Skill 'python' has no YAML frontmatter",
    ):
        repository.list()


def test_list_raises_when_frontmatter_is_not_a_mapping(
    repository: SkillRepository,
    skills_root: Path,
) -> None:
    create_skill(
        skills_root,
        "python",
        """\
---
- one
- two
---
Content.
""",
    )

    with pytest.raises(
        ValueError,
        match="Skill 'python' frontmatter must be a mapping",
    ):
        repository.list()


def test_list_raises_when_frontmatter_contains_invalid_yaml(
    repository: SkillRepository,
    skills_root: Path,
) -> None:
    create_skill(
        skills_root,
        "python",
        """\
---
name: [invalid
---
Content.
""",
    )

    with pytest.raises(yaml.YAMLError):
        repository.list()


def test_list_ignores_files_outside_skill_directories(
    repository: SkillRepository,
    skills_root: Path,
) -> None:
    skills_root.mkdir(parents=True)
    (skills_root / "SKILL.md").write_text(
        "Not a skill directory.",
        encoding="utf-8",
    )

    create_skill(
        skills_root,
        "python",
        """\
---
name: Python
description: Python skill.
---
Content.
""",
    )

    assert repository.list() == [
        {
            "name": "Python",
            "description": "Python skill.",
        }
    ]


def test_read_returns_complete_skill_content(
    repository: SkillRepository,
    skills_root: Path,
) -> None:
    content = """\
---
name: Python
description: Python skill.
---

# Python

## Instructions

- Follow PEP 8.
- Write tests.
"""

    create_skill(skills_root, "python", content)

    assert repository.read("python") == content


def test_read_preserves_unicode(
    repository: SkillRepository,
    skills_root: Path,
) -> None:
    content = """\
---
name: Python
description: Навыки разработки.
---

# Инструкции

Пиши тесты.
"""

    create_skill(skills_root, "python", content)

    assert repository.read("python") == content


def test_read_raises_when_skill_does_not_exist(
    repository: SkillRepository,
) -> None:
    with pytest.raises(FileNotFoundError):
        repository.read("missing")


def test_read_raises_when_skill_file_does_not_exist(
    repository: SkillRepository,
    skills_root: Path,
) -> None:
    (skills_root / "skills" / "python").mkdir(parents=True)

    with pytest.raises(FileNotFoundError):
        repository.read("python")


@pytest.mark.parametrize(
    "name",
    [
        "../outside",
        "../../outside",
        "/tmp/outside",
        "python/../../outside",
    ],
)
def test_read_rejects_paths_outside_skills_directory(
    repository: SkillRepository,
    name: str,
) -> None:
    with pytest.raises(
        ValueError,
        match="Skill path must be inside skills directory",
    ):
        repository.read(name)


def test_read_allows_nested_skill_directory(
    repository: SkillRepository,
    skills_root: Path,
) -> None:
    content = """\
---
name: Advanced Python
description: Advanced skill.
---
Content.
"""
    skill_file = skills_root / "skills" / "python" / "advanced" / "SKILL.md"
    skill_file.parent.mkdir(parents=True)
    skill_file.write_text(content, encoding="utf-8")

    assert repository.read("python/advanced") == content
