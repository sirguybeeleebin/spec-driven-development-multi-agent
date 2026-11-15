import pytest

from internal.parsers.skill import parse_skill


def test_parse_skill_returns_metadata_and_content():
    text = """---
name: user-management
description: Manages user creation and deletion.
---

# User management

Instructions for managing users.
"""

    assert parse_skill(text) == {
        "name": "user-management",
        "description": "Manages user creation and deletion.",
        "content": "# User management\n\nInstructions for managing users.",
        "scripts": [],
        "references": [],
        "assets": [],
    }


def test_parse_skill_parses_multiline_description():
    text = """---
name: user-management
description: Manages users.
  Creates new users.
  Deletes existing users.
---

Instructions.
"""

    result = parse_skill(text)

    assert result["description"] == ("Manages users. Creates new users. Deletes existing users.")


def test_parse_skill_parses_indented_metadata_values():
    text = """---
name: user-management
description:
  Manages users.
  Creates new users.
---

Instructions.
"""

    result = parse_skill(text)

    assert result["description"] == "Manages users. Creates new users."


def test_parse_skill_strips_content_whitespace():
    text = """---
name: user-management
description: Manages users.
---


  Instructions for managing users.


"""

    assert parse_skill(text)["content"] == "Instructions for managing users."


def test_parse_skill_returns_empty_collections():
    text = """---
name: user-management
description: Manages users.
---

Instructions.
"""

    result = parse_skill(text)

    assert result["scripts"] == []
    assert result["references"] == []
    assert result["assets"] == []


def test_parse_skill_accepts_name_with_numbers_and_hyphens():
    text = """---
name: user-123-management
description: Manages users.
---

Instructions.
"""

    assert parse_skill(text)["name"] == "user-123-management"


def test_parse_skill_accepts_single_segment_name():
    text = """---
name: users
description: Manages users.
---

Instructions.
"""

    assert parse_skill(text)["name"] == "users"


def test_parse_skill_accepts_name_at_maximum_length():
    name = "a" * 64
    text = f"""---
name: {name}
description: Manages users.
---

Instructions.
"""

    assert parse_skill(text)["name"] == name


def test_parse_skill_accepts_description_at_maximum_length():
    description = "a" * 1024
    text = f"""---
name: users
description: {description}
---

Instructions.
"""

    assert parse_skill(text)["description"] == description


@pytest.mark.parametrize(
    "text",
    [
        "",
        "# Skill\n\nInstructions.",
        "name: users\ndescription: Manages users.",
        "---\nname: users\ndescription: Manages users.",
        "---\nname: users\ndescription: Manages users.\n",
    ],
)
def test_parse_skill_raises_when_frontmatter_is_missing(text):
    with pytest.raises(ValueError, match="missing frontmatter block"):
        parse_skill(text)


@pytest.mark.parametrize(
    "name",
    [
        "User",
        "user_management",
        "user management",
        "user--management",
        "-users",
        "users-",
        "users-123-",
        "a" * 65,
    ],
)
def test_parse_skill_raises_for_invalid_name(name):
    text = f"""---
name: {name}
description: Manages users.
---

Instructions.
"""

    with pytest.raises(ValueError, match="invalid name format"):
        parse_skill(text)


def test_parse_skill_raises_for_missing_name():
    text = """---
description: Manages users.
---

Instructions.
"""

    with pytest.raises(ValueError, match="missing or empty 'name'"):
        parse_skill(text)


def test_parse_skill_raises_for_empty_name():
    text = """---
name:
description: Manages users.
---

Instructions.
"""

    with pytest.raises(ValueError, match="missing or empty 'name'"):
        parse_skill(text)


def test_parse_skill_raises_for_missing_description():
    text = """---
name: users
---

Instructions.
"""

    with pytest.raises(ValueError, match="missing or empty 'description'"):
        parse_skill(text)


def test_parse_skill_raises_for_empty_description():
    text = """---
name: users
description:
---

Instructions.
"""

    with pytest.raises(ValueError, match="missing or empty 'description'"):
        parse_skill(text)


def test_parse_skill_raises_when_description_exceeds_maximum_length():
    description = "a" * 1025
    text = f"""---
name: users
description: {description}
---

Instructions.
"""

    with pytest.raises(ValueError, match="description exceeds 1024 characters"):
        parse_skill(text)


@pytest.mark.parametrize(
    "key",
    [
        "1name",
        "_name",
        "name!",
        "name.with.dots",
        "name with spaces",
    ],
)
def test_parse_skill_raises_for_invalid_frontmatter_key(key):
    text = f"""---
{key}: users
description: Manages users.
---

Instructions.
"""

    with pytest.raises(ValueError, match="invalid frontmatter key"):
        parse_skill(text)


def test_parse_skill_raises_for_empty_frontmatter_key():
    text = """---
name: users
description: Manages users.
: missing key
---

Instructions.
"""

    with pytest.raises(ValueError, match="invalid frontmatter key"):
        parse_skill(text)


def test_parse_skill_raises_for_duplicate_keys():
    text = """---
name: users
name: user-management
description: Manages users.
---

Instructions.
"""

    with pytest.raises(ValueError, match="duplicate frontmatter key: name"):
        parse_skill(text)


def test_parse_skill_raises_for_duplicate_key_after_multiline_value():
    text = """---
name: users
description: Manages users.
  Creates and deletes users.
description: Another description.
---

Instructions.
"""

    with pytest.raises(ValueError, match="duplicate frontmatter key: description"):
        parse_skill(text)


@pytest.mark.parametrize(
    "line",
    [
        "invalid line",
        "- invalid entry",
    ],
)
def test_parse_skill_raises_for_invalid_frontmatter_line(line):
    text = f"""---
name: users
description: Manages users.
{line}
---

Instructions.
"""

    with pytest.raises(ValueError, match="invalid frontmatter line"):
        parse_skill(text)


def test_parse_skill_accepts_indented_frontmatter_continuation():
    text = """---
name: users
description: Manages users.
  Additional description.
---

Instructions.
"""

    result = parse_skill(text)

    assert result["description"] == "Manages users. Additional description."


def test_parse_skill_raises_when_content_is_empty():
    text = """---
name: users
description: Manages users.
---
"""

    with pytest.raises(ValueError, match="content cannot be empty"):
        parse_skill(text)


def test_parse_skill_raises_when_content_contains_only_whitespace():
    text = """---
name: users
description: Manages users.
---



"""

    with pytest.raises(ValueError, match="content cannot be empty"):
        parse_skill(text)


def test_parse_skill_preserves_unknown_metadata_fields_only_in_parsing():
    text = """---
name: users
description: Manages users.
version: 1
author: Sergey
---

Instructions.
"""

    assert parse_skill(text) == {
        "name": "users",
        "description": "Manages users.",
        "content": "Instructions.",
        "scripts": [],
        "references": [],
        "assets": [],
    }


def test_parse_skill_accepts_underscore_and_hyphen_in_metadata_keys():
    text = """---
name: users
description: Manages users.
custom_key: first
custom-key: second
---

Instructions.
"""

    result = parse_skill(text)

    assert result["name"] == "users"
    assert result["description"] == "Manages users."
