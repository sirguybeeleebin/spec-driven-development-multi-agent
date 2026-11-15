from unittest.mock import AsyncMock, Mock

import pytest

from internal.tools.load_skill import LoadSkillTool


@pytest.fixture
def loader() -> Mock:
    loader = Mock()
    loader.load = AsyncMock()
    return loader


@pytest.fixture
def tool(loader: Mock) -> LoadSkillTool:
    return LoadSkillTool(loader=loader)


def test_name_returns_load_skill_tool_name(tool: LoadSkillTool) -> None:
    assert tool.name == "load_skill"


def test_get_openai_schema_returns_function_schema(
    tool: LoadSkillTool,
) -> None:
    schema = tool.get_openai_schema()

    assert schema["type"] == "function"
    assert schema["function"]["name"] == tool.name
    assert schema["function"]["strict"] is True
    assert schema["function"]["parameters"] == {
        "type": "object",
        "properties": {
            "name": {
                "type": "string",
                "description": (
                    "Exact name of the skill to load, as listed in the `# Skills` section of the system prompt."
                ),
            },
        },
        "required": ["name"],
        "additionalProperties": False,
    }


@pytest.mark.asyncio
async def test_execute_loads_skill(
    tool: LoadSkillTool,
    loader: Mock,
) -> None:
    skill = {
        "name": "python-testing",
        "description": "Write Python tests",
        "content": "# Testing\n\nUse pytest.",
        "scripts": [],
        "references": [],
        "assets": [],
    }
    loader.load.return_value = skill

    result = await tool.execute({"name": "python-testing"})

    loader.load.assert_awaited_once_with("python-testing")
    assert result == {
        "ok": True,
        **skill,
    }


@pytest.mark.asyncio
async def test_execute_returns_all_skill_fields(
    tool: LoadSkillTool,
    loader: Mock,
) -> None:
    skill = {
        "name": "code-review",
        "description": "Review code",
        "content": "Review instructions",
        "scripts": ["review.py"],
        "references": ["guide.md"],
        "assets": ["diagram.png"],
        "custom": "value",
    }
    loader.load.return_value = skill

    result = await tool.execute({"name": "code-review"})

    assert result["ok"] is True
    assert result["custom"] == "value"
    assert result["scripts"] == ["review.py"]
    assert result["references"] == ["guide.md"]
    assert result["assets"] == ["diagram.png"]


@pytest.mark.asyncio
async def test_execute_passes_exact_skill_name_to_loader(
    tool: LoadSkillTool,
    loader: Mock,
) -> None:
    loader.load.return_value = {"name": "my-skill"}

    await tool.execute({"name": "  my-skill  "})

    loader.load.assert_awaited_once_with("  my-skill  ")


@pytest.mark.asyncio
async def test_execute_raises_type_error_for_non_string_name(
    tool: LoadSkillTool,
    loader: Mock,
) -> None:
    with pytest.raises(TypeError, match="'name' must be a string"):
        await tool.execute({"name": 123})

    loader.load.assert_not_awaited()


@pytest.mark.asyncio
async def test_execute_raises_key_error_when_name_is_missing(
    tool: LoadSkillTool,
    loader: Mock,
) -> None:
    with pytest.raises(KeyError):
        await tool.execute({})

    loader.load.assert_not_awaited()


@pytest.mark.asyncio
async def test_execute_propagates_loader_error(
    tool: LoadSkillTool,
    loader: Mock,
) -> None:
    loader.load.side_effect = ValueError("Skill not found")

    with pytest.raises(ValueError, match="Skill not found"):
        await tool.execute({"name": "missing-skill"})

    loader.load.assert_awaited_once_with("missing-skill")


@pytest.mark.asyncio
async def test_execute_propagates_loader_exception(
    tool: LoadSkillTool,
    loader: Mock,
) -> None:
    loader.load.side_effect = OSError("Cannot read skill")

    with pytest.raises(OSError, match="Cannot read skill"):
        await tool.execute({"name": "python-testing"})
