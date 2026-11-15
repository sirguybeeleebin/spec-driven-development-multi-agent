from unittest.mock import Mock

import pytest

from models import Tools
from tools.load_skill import LoadSkillTool, SkillRepository


def test_name_returns_load_skill_tool_name():
    repository = Mock(spec=SkillRepository)
    tool = LoadSkillTool(repository=repository)

    assert tool.name == Tools.LOAD_SKILL


def test_get_openai_schema():
    repository = Mock(spec=SkillRepository)
    tool = LoadSkillTool(repository=repository)

    assert tool.get_openai_schema() == {
        "type": "function",
        "function": {
            "name": Tools.LOAD_SKILL,
            "description": (
                "Load the full content of a skill. "
                "Choose the skill by matching its description in the "
                "`# Skills` section of the system prompt to the current task. "
                "Pass the exact skill name listed there. "
                "Use this tool when you need the detailed instructions "
                "or conventions provided by that skill."
            ),
            "strict": True,
            "parameters": {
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
            },
        },
    }


@pytest.mark.asyncio
async def test_execute_loads_skill_content():
    repository = Mock(spec=SkillRepository)
    repository.get.return_value = "# Python Testing\n\nUse pytest."

    tool = LoadSkillTool(repository=repository)

    result = await tool.execute({"name": "python-testing"})

    repository.get.assert_called_once_with("python-testing")
    assert result == {
        "ok": True,
        "name": "python-testing",
        "content": "# Python Testing\n\nUse pytest.",
    }


@pytest.mark.asyncio
async def test_execute_returns_empty_skill_content():
    repository = Mock(spec=SkillRepository)
    repository.get.return_value = ""

    tool = LoadSkillTool(repository=repository)

    result = await tool.execute({"name": "empty-skill"})

    repository.get.assert_called_once_with("empty-skill")
    assert result == {
        "ok": True,
        "name": "empty-skill",
        "content": "",
    }


@pytest.mark.asyncio
async def test_execute_preserves_skill_content():
    content = "  # Skill\n\n- First rule\n- Second rule\n"

    repository = Mock(spec=SkillRepository)
    repository.get.return_value = content

    tool = LoadSkillTool(repository=repository)

    result = await tool.execute({"name": "formatting"})

    assert result["content"] == content


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "name",
    [
        None,
        123,
        [],
        {},
    ],
)
async def test_execute_rejects_non_string_name(name: object):
    repository = Mock(spec=SkillRepository)
    tool = LoadSkillTool(repository=repository)

    with pytest.raises(TypeError, match="'name' must be a string"):
        await tool.execute({"name": name})

    repository.get.assert_not_called()


@pytest.mark.asyncio
async def test_execute_propagates_repository_error():
    repository = Mock(spec=SkillRepository)
    repository.get.side_effect = OSError("Skill repository unavailable")

    tool = LoadSkillTool(repository=repository)

    with pytest.raises(OSError, match="Skill repository unavailable"):
        await tool.execute({"name": "python-testing"})

    repository.get.assert_called_once_with("python-testing")


@pytest.mark.asyncio
async def test_execute_passes_exact_skill_name_to_repository():
    repository = Mock(spec=SkillRepository)
    repository.get.return_value = "Skill content"

    tool = LoadSkillTool(repository=repository)
    name = "Python Testing & Conventions"

    await tool.execute({"name": name})

    repository.get.assert_called_once_with(name)
