from jinja2 import Template

from internal.templates.builder import (
    BUILDER_FINAL,
    BUILDER_SYSTEM,
    BUILDER_USER_TEMPLATE,
)


def test_builder_templates_are_jinja_templates():
    assert isinstance(BUILDER_SYSTEM, Template)
    assert isinstance(BUILDER_USER_TEMPLATE, Template)
    assert isinstance(BUILDER_FINAL, Template)


def test_builder_system_contains_role_and_instructions():
    result = BUILDER_SYSTEM.render()

    assert "You are Task Builder" in result
    assert "Help the user create and refine the current task section" in result
    assert "Work only with the current section." in result
    assert "Preserve existing information unless the user requests changes." in result
    assert "Return the complete updated section content." in result


def test_builder_user_template_renders_context():
    result = BUILDER_USER_TEMPLATE.render(
        section="Goal",
        content="Implement checkout service.",
        comment="Add support for discounts.",
        skills=[],
    )

    assert "# Section" in result
    assert "Goal" in result
    assert "# Current Content" in result
    assert "Implement checkout service." in result
    assert "# User Message" in result
    assert "Add support for discounts." in result
    assert "# Available Skills" in result


def test_builder_user_template_renders_skills():
    skills = [
        {
            "name": "task-goal-build",
            "content": "Describe the expected task outcome.",
        },
        {
            "name": "task-specification",
            "content": "Keep the specification unambiguous.",
        },
    ]

    result = BUILDER_USER_TEMPLATE.render(
        section="Goal",
        content="Existing goal",
        comment="Improve the goal",
        skills=skills,
    )

    assert '"name": "task-goal-build"' in result
    assert '"content": "Describe the expected task outcome."' in result
    assert '"name": "task-specification"' in result
    assert '"content": "Keep the specification unambiguous."' in result


def test_builder_user_template_renders_empty_values():
    result = BUILDER_USER_TEMPLATE.render(
        section=None,
        content=None,
        comment=None,
        skills=[],
    )

    assert "_ (none) _" in result
    assert "_ (empty) _" in result


def test_builder_user_template_renders_missing_values():
    result = BUILDER_USER_TEMPLATE.render()

    assert "_ (none) _" in result
    assert "_ (empty) _" in result


def test_builder_final_contains_json_response_schema():
    result = BUILDER_FINAL.render()

    assert "Return the result as a valid JSON object" in result
    assert '"summary":' in result
    assert '"content":' in result
    assert '"notes":' in result
    assert "complete updated section content" in result
    assert "Return only the JSON object." in result
