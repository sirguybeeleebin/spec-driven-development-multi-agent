from __future__ import annotations

import json
from types import SimpleNamespace

from internal.templates.researcher import (
    RESEARCHER_FINAL,
    RESEARCHER_SYSTEM,
    RESEARCHER_USER_TEMPLATE,
)


def test_researcher_system_contains_role_and_goal() -> None:
    result = RESEARCHER_SYSTEM.render()

    assert "# Role" in result
    assert "Senior Software Developer" in result
    assert "# Goal" in result
    assert "Investigate the current state of the project" in result
    assert "Identify existing components, implementations, dependencies" in result


def test_researcher_system_contains_research_data() -> None:
    result = RESEARCHER_SYSTEM.render()

    assert "# Research Data" in result

    for field in (
        "task.goal",
        "task.participants",
        "task.sequence",
        "skills",
    ):
        assert f"`{field}`" in result


def test_researcher_system_contains_research_approach() -> None:
    result = RESEARCHER_SYSTEM.render()

    assert "# Research Approach" in result
    assert "Analyze the task goal" in result
    assert "Examine the participants and their interfaces" in result
    assert "Identify project components related to the participants" in result
    assert "Locate relevant source files and existing implementations" in result
    assert "Compare actual implementations with the supplied interfaces" in result
    assert "Examine component responsibilities and dependencies" in result
    assert "Trace interactions between related components" in result
    assert "Identify implemented functionality, partial implementations" in result
    assert "Support findings with evidence from the project source code" in result


def test_researcher_system_contains_expected_result() -> None:
    result = RESEARCHER_SYSTEM.render()

    assert "# Expected Result" in result
    assert "Summary of the current project state" in result
    assert "Paths and descriptions of identified components" in result
    assert "Implementation status of each component" in result
    assert "Discrepancies between the implementation and specification" in result
    assert "Verified dependencies between components" in result
    assert "Additional relevant findings and observations" in result


def test_researcher_user_template_renders_task_goal() -> None:
    result = RESEARCHER_USER_TEMPLATE.render(
        task=SimpleNamespace(
            goal="Implement product retrieval.",
            participants=[],
            sequence="ProductService -> ProductRepository",
        ),
        skills=[],
    )

    assert "# Task Specification" in result
    assert "## Goal" in result
    assert "Implement product retrieval." in result


def test_researcher_user_template_renders_participants() -> None:
    participants = [
        SimpleNamespace(
            fqn="shop.repositories.ProductRepository",
            role="Repository",
            interface="def get(product_id: int) -> dict | None: ...",
        ),
        SimpleNamespace(
            fqn="shop.services.ProductService",
            role="Service",
            interface="def get_product(product_id: int) -> dict: ...",
        ),
    ]

    result = RESEARCHER_USER_TEMPLATE.render(
        task=SimpleNamespace(
            goal="Implement product retrieval.",
            participants=participants,
            sequence="ProductService -> ProductRepository",
        ),
        skills=[],
    )

    assert "## Participants" in result

    assert "### `shop.repositories.ProductRepository`" in result
    assert "Role: `Repository`" in result
    assert "def get(product_id: int) -> dict | None: ..." in result

    assert "### `shop.services.ProductService`" in result
    assert "Role: `Service`" in result
    assert "def get_product(product_id: int) -> dict: ..." in result


def test_researcher_user_template_renders_multiple_participants() -> None:
    participants = [
        SimpleNamespace(
            fqn=f"shop.components.Component{i}",
            role=f"Role{i}",
            interface=f"def execute_{i}() -> None: ...",
        )
        for i in range(3)
    ]

    result = RESEARCHER_USER_TEMPLATE.render(
        task=SimpleNamespace(
            goal="Implement the task.",
            participants=participants,
            sequence="Component0 -> Component1 -> Component2",
        ),
        skills=[],
    )

    for participant in participants:
        assert f"### `{participant.fqn}`" in result
        assert f"Role: `{participant.role}`" in result
        assert participant.interface in result


def test_researcher_user_template_renders_sequence() -> None:
    sequence = "ProductAPI -> ProductService -> ProductRepository"

    result = RESEARCHER_USER_TEMPLATE.render(
        task=SimpleNamespace(
            goal="Implement product retrieval.",
            participants=[],
            sequence=sequence,
        ),
        skills=[],
    )

    assert "## Sequence" in result
    assert sequence in result


def test_researcher_user_template_renders_skills() -> None:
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

    result = RESEARCHER_USER_TEMPLATE.render(
        task=SimpleNamespace(
            goal="Implement product retrieval.",
            participants=[],
            sequence="",
        ),
        skills=skills,
    )

    rendered_skills = json.loads(result.split("## Available Skills", maxsplit=1)[1])

    assert rendered_skills == skills


def test_researcher_user_template_renders_empty_skills() -> None:
    result = RESEARCHER_USER_TEMPLATE.render(
        task=SimpleNamespace(
            goal="Implement product retrieval.",
            participants=[],
            sequence="",
        ),
        skills=[],
    )

    assert "## Available Skills" in result
    assert "_ (none) _" in result


def test_researcher_user_template_renders_empty_participants() -> None:
    result = RESEARCHER_USER_TEMPLATE.render(
        task=SimpleNamespace(
            goal="Implement product retrieval.",
            participants=[],
            sequence="",
        ),
        skills=[],
    )

    assert "## Participants" in result
    assert "## Sequence" in result


def test_researcher_final_contains_json_structure() -> None:
    result = RESEARCHER_FINAL.render()

    assert "# Research Report" in result
    assert "Return the research findings as a JSON object" in result

    assert '"summary"' in result
    assert '"components"' in result
    assert '"dependencies"' in result
    assert '"notes"' in result

    assert "Return the completed JSON object." in result


def test_researcher_final_defines_component_fields() -> None:
    result = RESEARCHER_FINAL.render()

    assert '"path": "Path to the existing component relative to the project workspace."' in result
    assert '"description": "Description of the component and its actual current implementation."' in result
    assert '"status": "implemented | partially_implemented | not_implemented"' in result
    assert '"changes": [' in result
    assert '"Observed discrepancy between the current implementation and the task specification."' in result


def test_researcher_final_defines_dependency_fields() -> None:
    result = RESEARCHER_FINAL.render()

    assert '"from": "Path to the source component."' in result
    assert '"to": "Path to the target component."' in result
    assert '"description": "Description of the verified dependency."' in result


def test_researcher_final_defines_notes() -> None:
    result = RESEARCHER_FINAL.render()

    assert '"notes": [' in result
    assert '"Additional findings and observations."' in result
