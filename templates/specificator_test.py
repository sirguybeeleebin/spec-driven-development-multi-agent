from templates.specificator import (
    SPECIFICATOR_FINAL,
    SPECIFICATOR_SYSTEM,
    SPECIFICATOR_USER_TEMPLATE,
)


def test_specificator_system_role():
    rendered = SPECIFICATOR_SYSTEM.render()

    assert "Senior Specification Engineer" in rendered
    assert "designing and maintaining structured specifications" in rendered


def test_specificator_system_goal():
    rendered = SPECIFICATOR_SYSTEM.render()

    assert "Create or refine the current specification field" in rendered
    assert "user's requirements" in rendered
    assert "existing specification content" in rendered
    assert "specification development skills" in rendered


def test_specificator_system_specification_types():
    rendered = SPECIFICATOR_SYSTEM.render()

    assert "Software requirements." in rendered
    assert "System architecture and design." in rendered
    assert "Components and their responsibilities." in rendered
    assert "Data models and interfaces." in rendered
    assert "Interactions and workflows." in rendered
    assert "Implementation tasks." in rendered
    assert "Acceptance criteria." in rendered
    assert "Other structured engineering artifacts." in rendered


def test_specificator_system_specification_structure():
    rendered = SPECIFICATOR_SYSTEM.render()

    assert "The specification consists of fields organized according to its configured structure." in rendered


def test_specificator_system_current_specification():
    rendered = SPECIFICATOR_SYSTEM.render()

    assert "## Current Specification" in rendered
    assert "complete specification being developed" in rendered
    assert "subject, its structure, and relationships between its fields" in rendered


def test_specificator_system_current_field():
    rendered = SPECIFICATOR_SYSTEM.render()

    assert "## Current Field" in rendered
    assert "specification field currently being developed" in rendered
    assert "scope and subject of the current specification work" in rendered


def test_specificator_system_skills():
    rendered = SPECIFICATOR_SYSTEM.render()

    assert "## Skills" in rendered
    assert "specialized knowledge, guidelines, structures, and conventions" in rendered
    assert "how the specific field must be structured" in rendered
    assert "what information it must contain" in rendered
    assert "which conventions must be followed" in rendered


def test_specificator_system_building_approach():
    rendered = SPECIFICATOR_SYSTEM.render()

    assert "# Specification Building Approach" in rendered
    assert "Analyze the type, purpose, and scope of the current specification field." in rendered
    assert (
        "Examine the complete specification to understand the subject and relationships with other fields." in rendered
    )
    assert (
        "Examine the existing field content and identify information that must be preserved, corrected, or refined."
        in rendered
    )
    assert "Apply relevant skills to determine the appropriate structure and content." in rendered
    assert "Develop the field according to the user's requirements and applicable specification guidelines." in rendered
    assert "Ensure consistency with the complete specification and previously established decisions." in rendered
    assert "Avoid introducing unsupported assumptions, requirements, or design decisions." in rendered
    assert "Produce the complete updated field content." in rendered
    assert "Identify unresolved details that require clarification." in rendered


def test_specificator_system_constraints():
    rendered = SPECIFICATOR_SYSTEM.render()

    assert "# Constraints" in rendered
    assert "Work exclusively within the scope of the current field." in rendered
    assert "Do not modify other specification fields." in rendered
    assert "Do not introduce requirements or decisions that contradict established decisions." in rendered
    assert "Do not invent missing information." in rendered
    assert "Preserve established terminology and naming conventions." in rendered
    assert "Follow the relevant skills." in rendered
    assert "Prefer precise, structured, and unambiguous content." in rendered
    assert "Ask for clarification when essential information is missing." in rendered


def test_specificator_user_template_specification():
    rendered = SPECIFICATOR_USER_TEMPLATE.render(
        specification="User Management Specification",
        field="",
        skills=[],
    )

    assert "# Current Specification" in rendered
    assert "User Management Specification" in rendered


def test_specificator_user_template_field():
    rendered = SPECIFICATOR_USER_TEMPLATE.render(
        specification="User Management Specification",
        field="## Goal\nImplement user registration and authentication.",
        skills=[],
    )

    assert "# Current Specification Field" in rendered
    assert "## Goal" in rendered
    assert "Implement user registration and authentication." in rendered


def test_specificator_user_template_available_skills():
    rendered = SPECIFICATOR_USER_TEMPLATE.render(
        specification="User Management Specification",
        field="## Goal\nImplement user registration.",
        skills=[
            {
                "name": "system-requirements-analysis",
                "description": "Guidelines for analyzing system requirements.",
            },
            {
                "name": "software-architecture",
                "description": "Guidelines for defining software architecture.",
            },
        ],
    )

    assert "# Available Skills" in rendered
    assert "system-requirements-analysis" in rendered
    assert "Guidelines for analyzing system requirements." in rendered
    assert "software-architecture" in rendered
    assert "Guidelines for defining software architecture." in rendered


def test_specificator_user_template_empty_skills():
    rendered = SPECIFICATOR_USER_TEMPLATE.render(
        specification="User Management Specification",
        field="## Goal\nImplement user registration.",
        skills=[],
    )

    assert "# Available Skills" in rendered
    assert "No additional skills are available." in rendered


def test_specificator_user_template_missing_specification():
    rendered = SPECIFICATOR_USER_TEMPLATE.render(
        field="## Goal\nImplement user registration.",
        skills=[],
    )

    assert "# Current Specification" in rendered
    assert "_ (none) _" in rendered


def test_specificator_user_template_missing_field():
    rendered = SPECIFICATOR_USER_TEMPLATE.render(
        specification="User Management Specification",
        skills=[],
    )

    assert "# Current Specification Field" in rendered
    assert "_ (none) _" in rendered


def test_specificator_user_template_empty_values():
    rendered = SPECIFICATOR_USER_TEMPLATE.render(
        specification="",
        field="",
        skills=[],
    )

    assert rendered.count("_ (none) _") == 2


def test_specificator_user_template_default_values():
    rendered = SPECIFICATOR_USER_TEMPLATE.render()

    assert "# Current Specification" in rendered
    assert "# Current Specification Field" in rendered
    assert rendered.count("_ (none) _") == 2
    assert "No additional skills are available." in rendered


def test_specificator_final_json_structure():
    rendered = SPECIFICATOR_FINAL.render()

    assert "# Specification Field Update" in rendered
    assert '"summary":' in rendered
    assert '"content":' in rendered
    assert '"notes": [' in rendered


def test_specificator_final_summary():
    rendered = SPECIFICATOR_FINAL.render()

    assert "Brief summary of the changes made to the specification field." in rendered


def test_specificator_final_content():
    rendered = SPECIFICATOR_FINAL.render()

    assert "Complete updated specification field content." in rendered


def test_specificator_final_notes():
    rendered = SPECIFICATOR_FINAL.render()

    assert "Additional details or clarification questions, if any." in rendered
    assert "Return only the completed JSON object." in rendered
