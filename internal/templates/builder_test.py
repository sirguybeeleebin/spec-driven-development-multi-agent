from __future__ import annotations

import json

from internal.templates.builder import (
    BUILDER_FINAL,
    BUILDER_SYSTEM,
    BUILDER_USER_TEMPLATE,
)


def test_builder_system_contains_role_and_goal() -> None:
    result = BUILDER_SYSTEM.render()

    assert "# Role" in result
    assert "Senior Software Developer" in result
    assert "# Goal" in result
    assert "Create and refine the current task specification section" in result


def test_builder_system_contains_building_approach() -> None:
    result = BUILDER_SYSTEM.render()

    assert "# Building Approach" in result
    assert "Understand the purpose and structure" in result
    assert "Analyze the user's instructions" in result
    assert "Apply the relevant skills" in result
    assert "Preserve existing information" in result
    assert "Produce the complete updated section content" in result


def test_builder_system_contains_expected_result() -> None:
    result = BUILDER_SYSTEM.render()

    assert "# Expected Result" in result
    assert "A brief summary of the changes" in result
    assert "The complete updated section content" in result
    assert "Additional details or clarification questions" in result


def test_builder_user_template_renders_section() -> None:
    result = BUILDER_USER_TEMPLATE.render(section="# Goal\n\nImplement checkout.")

    assert "# Section" in result
    assert "# Goal\n\nImplement checkout." in result


def test_builder_user_template_renders_skills() -> None:
    skills = [
        {
            "name": "python",
            "description": "Python development guidelines.",
        },
        {
            "name": "testing",
            "description": "Testing guidelines.",
        },
    ]

    result = BUILDER_USER_TEMPLATE.render(
        section="# Goal",
        skills=skills,
    )

    rendered_skills = json.loads(result.split("# Available Skills", maxsplit=1)[1])

    assert rendered_skills == skills


def test_builder_user_template_renders_empty_section() -> None:
    result = BUILDER_USER_TEMPLATE.render(
        section=None,
        skills=[],
    )

    assert "_ (none) _" in result


def test_builder_user_template_renders_empty_skills() -> None:
    result = BUILDER_USER_TEMPLATE.render(
        section="# Goal",
        skills=[],
    )

    assert "# Available Skills" in result
    assert "_ (none) _" in result


def test_builder_user_template_uses_default_for_empty_section() -> None:
    result = BUILDER_USER_TEMPLATE.render(
        section="",
        skills=[],
    )

    assert "_ (none) _" in result


def test_builder_final_contains_json_structure() -> None:
    result = BUILDER_FINAL.render()

    assert "Return the result as a JSON object" in result
    assert '"summary"' in result
    assert '"content"' in result
    assert '"notes"' in result
    assert "Return the completed JSON object." in result


def test_builder_final_defines_expected_fields() -> None:
    result = BUILDER_FINAL.render()

    assert '"summary": "Brief summary of the changes made to the section."' in result
    assert '"content": "Complete updated section content."' in result
    assert '"notes": [' in result
    assert '"Additional details or clarification questions, if any."' in result
