import pytest

from internal.models import Tools
from internal.tools.load_skill import LoadSkillTool


@pytest.fixture
def skills():
    return [
        {
            "name": "python-style",
            "description": "Python coding conventions",
            "content": "# Python Style\n\nUse type hints.",
        },
        {
            "name": "pytest-testing",
            "description": "Testing conventions",
            "content": "# Pytest\n\nWrite focused tests.",
        },
    ]


@pytest.fixture
def tool(skills):
    return LoadSkillTool(skills=skills)


def test_name_returns_load_skill_tool_name(tool):
    assert tool.name == Tools.LOAD_SKILL


def test_get_openai_schema_returns_expected_schema(tool):
    assert tool.get_openai_schema() == {
        "type": "function",
        "function": {
            "name": Tools.LOAD_SKILL,
            "description": (
                "Load the full content of a skill by its name. "
                "Use this tool when you need detailed instructions, "
                "conventions, or reference materials provided by a skill. "
                "Available skill names are listed in the system prompt "
                "under `# Skills`."
            ),
            "strict": True,
            "parameters": {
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
            },
        },
    }


def test_execute_returns_skill_content(tool):
    result = tool.execute({"name": "python-style"})

    assert result == {
        "ok": True,
        "name": "python-style",
        "content": "# Python Style\n\nUse type hints.",
    }


def test_execute_loads_another_skill(tool):
    result = tool.execute({"name": "pytest-testing"})

    assert result == {
        "ok": True,
        "name": "pytest-testing",
        "content": "# Pytest\n\nWrite focused tests.",
    }


def test_execute_returns_full_skill_content(tool):
    content = "# Skill\n\n" + ("Detailed instructions.\n" * 100)
    tool = LoadSkillTool(
        skills=[{"name": "long-skill", "content": content}],
    )

    result = tool.execute({"name": "long-skill"})

    assert result["content"] == content


def test_execute_raises_value_error_for_unknown_skill(tool):
    with pytest.raises(ValueError, match="skill not found: unknown"):
        tool.execute({"name": "unknown"})


def test_execute_raises_value_error_for_empty_name(tool):
    with pytest.raises(ValueError, match="skill not found: "):
        tool.execute({"name": ""})


@pytest.mark.parametrize(
    "name",
    [
        None,
        123,
        [],
        {},
    ],
)
def test_execute_rejects_non_string_name(tool, name):
    with pytest.raises(TypeError, match="'name' must be a string"):
        tool.execute({"name": name})


def test_execute_uses_exact_skill_name(tool):
    with pytest.raises(ValueError, match="skill not found: Python-Style"):
        tool.execute({"name": "Python-Style"})


def test_execute_does_not_modify_skill_data(tool, skills):
    original_skills = [skill.copy() for skill in skills]

    tool.execute({"name": "python-style"})

    assert skills == original_skills


def test_execute_returns_original_skill_content_reference(skills):
    tool = LoadSkillTool(skills=skills)

    result = tool.execute({"name": "python-style"})

    assert result["content"] is skills[0]["content"]


def test_init_with_empty_skills():
    tool = LoadSkillTool(skills=[])

    with pytest.raises(ValueError, match="skill not found: python-style"):
        tool.execute({"name": "python-style"})


def test_init_uses_last_skill_when_names_are_duplicated():
    tool = LoadSkillTool(
        skills=[
            {"name": "python-style", "content": "First version"},
            {"name": "python-style", "content": "Second version"},
        ],
    )

    result = tool.execute({"name": "python-style"})

    assert result["content"] == "Second version"


def test_execute_returns_empty_content():
    tool = LoadSkillTool(
        skills=[{"name": "empty-skill", "content": ""}],
    )

    result = tool.execute({"name": "empty-skill"})

    assert result == {
        "ok": True,
        "name": "empty-skill",
        "content": "",
    }


def test_execute_raises_key_error_when_skill_content_is_missing():
    tool = LoadSkillTool(skills=[{"name": "python-style"}])

    with pytest.raises(KeyError, match="content"):
        tool.execute({"name": "python-style"})


def test_init_raises_key_error_when_skill_name_is_missing():
    with pytest.raises(KeyError, match="name"):
        LoadSkillTool(skills=[{"content": "Skill content"}])
