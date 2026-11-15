from __future__ import annotations

from unittest.mock import Mock

import pytest

from internal.models import Tools
from internal.tools.load_skill import LoadSkillTool


def create_tool(repository: Mock | None = None) -> tuple[LoadSkillTool, Mock]:
    repository = repository or Mock()
    return LoadSkillTool(repository=repository), repository


def test_name() -> None:
    tool, _ = create_tool()

    assert tool.name == Tools.LOAD_SKILL


def test_get_openai_schema() -> None:
    tool, _ = create_tool()

    schema = tool.get_openai_schema()

    assert schema["type"] == "function"
    assert schema["function"]["name"] == Tools.LOAD_SKILL
    assert schema["function"]["strict"] is True
    assert schema["function"]["parameters"] == {
        "type": "object",
        "properties": {
            "name": {
                "type": "string",
                "description": (
                    "Exact name of the skill selected based on its "
                    "description in the `# Skills` section "
                    "of the system prompt."
                ),
            },
        },
        "required": ["name"],
        "additionalProperties": False,
    }


@pytest.mark.asyncio
async def test_execute_loads_skill() -> None:
    content = "# Python\n\nFollow Python conventions."
    tool, repository = create_tool()
    repository.get.return_value = content

    result = await tool.execute({"name": "python"})

    assert result == {
        "ok": True,
        "name": "python",
        "content": content,
    }
    repository.get.assert_called_once_with("python")


@pytest.mark.asyncio
async def test_execute_passes_exact_skill_name() -> None:
    tool, repository = create_tool()
    repository.get.return_value = "Skill content"

    await tool.execute({"name": "python-testing"})

    repository.get.assert_called_once_with("python-testing")


@pytest.mark.asyncio
async def test_execute_returns_empty_content() -> None:
    tool, repository = create_tool()
    repository.get.return_value = ""

    result = await tool.execute({"name": "empty-skill"})

    assert result == {
        "ok": True,
        "name": "empty-skill",
        "content": "",
    }


@pytest.mark.asyncio
async def test_execute_returns_multiline_content() -> None:
    content = "# Skill\n\n## Instructions\n\n- First instruction\n- Second instruction\n"
    tool, repository = create_tool()
    repository.get.return_value = content

    result = await tool.execute({"name": "skill"})

    assert result["content"] == content


@pytest.mark.asyncio
async def test_execute_returns_unicode_content() -> None:
    content = "# Навыки\n\nИспользуй UTF-8."
    tool, repository = create_tool()
    repository.get.return_value = content

    result = await tool.execute({"name": "python"})

    assert result["content"] == content


@pytest.mark.asyncio
async def test_execute_rejects_non_string_name() -> None:
    tool, repository = create_tool()

    with pytest.raises(TypeError, match="'name' must be a string"):
        await tool.execute({"name": 123})

    repository.get.assert_not_called()


@pytest.mark.asyncio
async def test_execute_propagates_missing_name_error() -> None:
    tool, repository = create_tool()

    with pytest.raises(KeyError, match="name"):
        await tool.execute({})

    repository.get.assert_not_called()


@pytest.mark.asyncio
async def test_execute_propagates_repository_error() -> None:
    tool, repository = create_tool()
    repository.get.side_effect = OSError("Cannot read skill")

    with pytest.raises(OSError, match="Cannot read skill"):
        await tool.execute({"name": "python"})


@pytest.mark.asyncio
async def test_execute_does_not_call_repository_for_invalid_name() -> None:
    tool, repository = create_tool()

    with pytest.raises(TypeError):
        await tool.execute({"name": None})

    repository.get.assert_not_called()
