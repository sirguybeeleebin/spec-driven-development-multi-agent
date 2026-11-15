import asyncio

import pytest

from internal.models import Tools
from internal.tools.load_skill import LoadSkillTool


class SampleSkillRepository:
    def __init__(self, skills: dict[str, str]) -> None:
        self.skills = skills
        self.read_names: list[str] = []

    def read(self, name: str) -> str:
        self.read_names.append(name)

        if name not in self.skills:
            raise FileNotFoundError(name)

        return self.skills[name]


def test_name_returns_load_skill_tool_name():
    repository = SampleSkillRepository({})
    tool = LoadSkillTool(repository=repository)

    assert tool.name == Tools.LOAD_SKILL


def test_get_openai_schema_returns_valid_schema():
    repository = SampleSkillRepository({})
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


def test_execute_loads_skill_by_name():
    content = "# Python Testing\n\nUse pytest for tests."
    repository = SampleSkillRepository({"python-testing": content})
    tool = LoadSkillTool(repository=repository)

    result = asyncio.run(tool.execute({"name": "python-testing"}))

    assert result == {
        "ok": True,
        "name": "python-testing",
        "content": content,
    }
    assert repository.read_names == ["python-testing"]


def test_execute_returns_complete_skill_content():
    content = (
        "---\n"
        "name: python-testing\n"
        "description: Python testing conventions\n"
        "---\n\n"
        "# Python Testing\n\n"
        "## Rules\n\n"
        "- Use pytest.\n"
        "- Keep tests independent.\n"
    )
    repository = SampleSkillRepository({"python-testing": content})
    tool = LoadSkillTool(repository=repository)

    result = asyncio.run(tool.execute({"name": "python-testing"}))

    assert result["content"] == content


def test_execute_preserves_unicode_content():
    content = "# Тестирование Python\n\nИспользуй pytest."
    repository = SampleSkillRepository({"python-testing": content})
    tool = LoadSkillTool(repository=repository)

    result = asyncio.run(tool.execute({"name": "python-testing"}))

    assert result["content"] == content


def test_execute_does_not_modify_skill_name():
    name = "python-testing"
    repository = SampleSkillRepository({name: "content"})
    tool = LoadSkillTool(repository=repository)

    result = asyncio.run(tool.execute({"name": name}))

    assert result["name"] == name
    assert repository.read_names == [name]


@pytest.mark.parametrize(
    "name",
    [
        123,
        None,
        [],
        {},
    ],
)
def test_execute_rejects_non_string_name(name):
    repository = SampleSkillRepository({})
    tool = LoadSkillTool(repository=repository)

    with pytest.raises(TypeError, match="'name' must be a string"):
        asyncio.run(tool.execute({"name": name}))

    assert repository.read_names == []


def test_execute_rejects_missing_name():
    repository = SampleSkillRepository({})
    tool = LoadSkillTool(repository=repository)

    with pytest.raises(KeyError, match="name"):
        asyncio.run(tool.execute({}))

    assert repository.read_names == []


def test_execute_propagates_skill_not_found_error():
    repository = SampleSkillRepository({})
    tool = LoadSkillTool(repository=repository)

    with pytest.raises(FileNotFoundError, match="unknown-skill"):
        asyncio.run(tool.execute({"name": "unknown-skill"}))

    assert repository.read_names == ["unknown-skill"]


def test_execute_loads_only_requested_skill():
    repository = SampleSkillRepository(
        {
            "python-testing": "Python testing instructions",
            "python-coding": "Python coding instructions",
            "task-building": "Task building instructions",
        }
    )
    tool = LoadSkillTool(repository=repository)

    result = asyncio.run(tool.execute({"name": "task-building"}))

    assert result["content"] == "Task building instructions"
    assert repository.read_names == ["task-building"]
