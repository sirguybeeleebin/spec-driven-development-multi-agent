from pathlib import Path

import pytest

from internal.repositories.skill import SkillRepository


@pytest.fixture
def root(tmp_path: Path) -> Path:
    return tmp_path


@pytest.fixture
def loader(root: Path) -> SkillRepository:
    return SkillRepository(root=root)


def create_skill(
    root: Path,
    name: str,
    content: str,
) -> Path:
    path = root / "skills" / name / "SKILL.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


@pytest.mark.asyncio
async def test_load_returns_skill_metadata_and_content(
    loader: SkillRepository,
    root: Path,
) -> None:
    create_skill(
        root,
        "python-testing",
        """---
name: python-testing
description: Write Python tests
---

# Testing

Use pytest.
""",
    )

    result = await loader.load("python-testing")

    assert result == {
        "name": "python-testing",
        "description": "Write Python tests",
        "content": "# Testing\n\nUse pytest.",
        "scripts": [],
        "references": [],
        "assets": [],
    }


@pytest.mark.asyncio
async def test_load_preserves_unicode(
    loader: SkillRepository,
    root: Path,
) -> None:
    create_skill(
        root,
        "python-testing",
        """---
name: python-testing
description: Тестирование Python
---

# Тестирование

Проверка поведения.
""",
    )

    result = await loader.load("python-testing")

    assert result["description"] == "Тестирование Python"
    assert result["content"] == "# Тестирование\n\nПроверка поведения."


@pytest.mark.asyncio
async def test_load_joins_multiline_description(
    loader: SkillRepository,
    root: Path,
) -> None:
    create_skill(
        root,
        "python-testing",
        """---
name: python-testing
description: First line
  second line
  third line
---

Content
""",
    )

    result = await loader.load("python-testing")

    assert result["description"] == "First line second line third line"


@pytest.mark.asyncio
async def test_load_ignores_empty_frontmatter_lines(
    loader: SkillRepository,
    root: Path,
) -> None:
    create_skill(
        root,
        "python-testing",
        """---

name: python-testing

description: Write tests

---

Content
""",
    )

    result = await loader.load("python-testing")

    assert result["name"] == "python-testing"
    assert result["description"] == "Write tests"


@pytest.mark.asyncio
async def test_load_accepts_additional_metadata(
    loader: SkillRepository,
    root: Path,
) -> None:
    create_skill(
        root,
        "python-testing",
        """---
name: python-testing
description: Write tests
license: MIT
allowed-tools: Read Write
---

Content
""",
    )

    result = await loader.load("python-testing")

    assert result["name"] == "python-testing"
    assert result["description"] == "Write tests"


@pytest.mark.asyncio
async def test_load_raises_when_frontmatter_is_missing(
    loader: SkillRepository,
    root: Path,
) -> None:
    create_skill(root, "python-testing", "# Python testing")

    with pytest.raises(ValueError, match="missing frontmatter"):
        await loader.load("python-testing")


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "frontmatter",
    [
        "name: python-testing\n",
        "description: Write tests\n",
    ],
)
async def test_load_raises_when_required_metadata_is_missing(
    loader: SkillRepository,
    root: Path,
    frontmatter: str,
) -> None:
    create_skill(
        root,
        "python-testing",
        f"---\n{frontmatter}---\n\nContent",
    )

    with pytest.raises(ValueError, match="missing or empty"):
        await loader.load("python-testing")


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "frontmatter",
    [
        "name: python-testing\nname: another-skill\ndescription: Write tests\n",
        "name: python-testing\ndescription: Write tests\nname: another-skill\n",
        "name: python-testing\ndescription: Write tests\ndescription: Other description\n",
    ],
)
async def test_load_raises_on_duplicate_metadata_keys(
    loader: SkillRepository,
    root: Path,
    frontmatter: str,
) -> None:
    create_skill(
        root,
        "python-testing",
        f"---\n{frontmatter}---\n\nContent",
    )

    with pytest.raises(ValueError, match="duplicate frontmatter key"):
        await loader.load("python-testing")


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "key",
    [
        "1name",
        "_name",
        "invalid key",
        "invalid.key",
    ],
)
async def test_load_raises_on_invalid_metadata_key(
    loader: SkillRepository,
    root: Path,
    key: str,
) -> None:
    create_skill(
        root,
        "python-testing",
        f"""---
name: python-testing
description: Write tests
{key}: value
---

Content
""",
    )

    with pytest.raises(ValueError, match="invalid frontmatter key"):
        await loader.load("python-testing")


@pytest.mark.asyncio
async def test_load_raises_on_invalid_frontmatter_line(
    loader: SkillRepository,
    root: Path,
) -> None:
    create_skill(
        root,
        "python-testing",
        """---
name: python-testing
description: Write tests
invalid line
---

Content
""",
    )

    with pytest.raises(ValueError, match="invalid frontmatter line"):
        await loader.load("python-testing")


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "name",
    [
        "Python-testing",
        "python_testing",
        "python--testing",
        "-python",
        "python-",
        "python testing",
        "python.testing",
    ],
)
async def test_load_raises_on_invalid_skill_name(
    loader: SkillRepository,
    root: Path,
    name: str,
) -> None:
    create_skill(
        root,
        "python-testing",
        f"""---
name: {name}
description: Write tests
---

Content
""",
    )

    with pytest.raises(ValueError, match="invalid name format"):
        await loader.load("python-testing")


@pytest.mark.asyncio
async def test_load_accepts_skill_name_with_64_characters(
    loader: SkillRepository,
    root: Path,
) -> None:
    name = "a" * 64
    create_skill(
        root,
        "python-testing",
        f"""---
name: {name}
description: Write tests
---

Content
""",
    )

    result = await loader.load("python-testing")

    assert result["name"] == name


@pytest.mark.asyncio
async def test_load_rejects_skill_name_longer_than_64_characters(
    loader: SkillRepository,
    root: Path,
) -> None:
    name = "a" * 65
    create_skill(
        root,
        "python-testing",
        f"""---
name: {name}
description: Write tests
---

Content
""",
    )

    with pytest.raises(ValueError, match="invalid name format"):
        await loader.load("python-testing")


@pytest.mark.asyncio
async def test_load_accepts_description_with_1024_characters(
    loader: SkillRepository,
    root: Path,
) -> None:
    description = "a" * 1024
    create_skill(
        root,
        "python-testing",
        f"""---
name: python-testing
description: {description}
---

Content
""",
    )

    result = await loader.load("python-testing")

    assert result["description"] == description


@pytest.mark.asyncio
async def test_load_rejects_description_longer_than_1024_characters(
    loader: SkillRepository,
    root: Path,
) -> None:
    description = "a" * 1025
    create_skill(
        root,
        "python-testing",
        f"""---
name: python-testing
description: {description}
---

Content
""",
    )

    with pytest.raises(ValueError, match="description exceeds"):
        await loader.load("python-testing")


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "content",
    [
        "",
        "   ",
        "\n\n",
    ],
)
async def test_load_raises_when_content_is_empty(
    loader: SkillRepository,
    root: Path,
    content: str,
) -> None:
    create_skill(
        root,
        "python-testing",
        f"""---
name: python-testing
description: Write tests
---
{content}""",
    )

    with pytest.raises(ValueError, match="content cannot be empty"):
        await loader.load("python-testing")


@pytest.mark.asyncio
async def test_load_strips_content_whitespace(
    loader: SkillRepository,
    root: Path,
) -> None:
    create_skill(
        root,
        "python-testing",
        """---
name: python-testing
description: Write tests
---


  Content

""",
    )

    result = await loader.load("python-testing")

    assert result["content"] == "Content"


@pytest.mark.asyncio
async def test_load_raises_when_skill_file_does_not_exist(
    loader: SkillRepository,
) -> None:
    with pytest.raises(FileNotFoundError):
        await loader.load("missing-skill")


@pytest.mark.asyncio
async def test_list_returns_skill_names_and_descriptions(
    loader: SkillRepository,
    root: Path,
) -> None:
    create_skill(
        root,
        "z-skill",
        """---
name: z-skill
description: Z description
---

Z content
""",
    )
    create_skill(
        root,
        "a-skill",
        """---
name: a-skill
description: A description
---

A content
""",
    )

    result = await loader.list()

    assert result == [
        {"name": "a-skill", "description": "A description"},
        {"name": "z-skill", "description": "Z description"},
    ]


@pytest.mark.asyncio
async def test_list_returns_empty_list_when_skills_directory_is_missing(
    loader: SkillRepository,
) -> None:
    assert await loader.list() == []


@pytest.mark.asyncio
async def test_list_ignores_directories_without_skill_file(
    loader: SkillRepository,
    root: Path,
) -> None:
    (root / "skills" / "incomplete-skill").mkdir(parents=True)

    create_skill(
        root,
        "python-testing",
        """---
name: python-testing
description: Write tests
---

Content
""",
    )

    result = await loader.list()

    assert result == [
        {"name": "python-testing", "description": "Write tests"},
    ]


@pytest.mark.asyncio
async def test_list_propagates_invalid_skill_error(
    loader: SkillRepository,
    root: Path,
) -> None:
    create_skill(
        root,
        "invalid-skill",
        """---
name: Invalid
description: Invalid skill
---

Content
""",
    )

    with pytest.raises(ValueError, match="invalid name format"):
        await loader.list()
