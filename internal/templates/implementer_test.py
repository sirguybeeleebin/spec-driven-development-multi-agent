from __future__ import annotations

import json
from types import SimpleNamespace

from internal.templates.implementer import (
    IMPLEMENTER_FINAL,
    IMPLEMENTER_SYSTEM,
    IMPLEMENTER_USER_TEMPLATE,
)


def test_implementer_system_contains_role_and_goal() -> None:
    result = IMPLEMENTER_SYSTEM.render()

    assert "# Role" in result
    assert "Senior Software Developer" in result
    assert "# Goal" in result
    assert "Implement the current participant" in result


def test_implementer_system_contains_implementation_data() -> None:
    result = IMPLEMENTER_SYSTEM.render()

    assert "# Implementation Data" in result

    for field in (
        "task.goal",
        "current_participant",
        "task.participants",
        "task.sequence",
        "constitution",
        "results.RESEARCHER",
        "skills",
    ):
        assert f"`{field}`" in result


def test_implementer_system_contains_implementation_approach() -> None:
    result = IMPLEMENTER_SYSTEM.render()

    assert "# Implementation Approach" in result
    assert "Analyze the task goal and current participant interface" in result
    assert "Examine the research findings" in result
    assert "Identify existing implementations and source files" in result
    assert "Study related participant interfaces and dependencies" in result
    assert "Analyze the expected interactions between participants" in result
    assert "Implement the current participant" in result
    assert "Verify compatibility with related components" in result
    assert "Report every created or modified file" in result


def test_implementer_system_contains_expected_result() -> None:
    result = IMPLEMENTER_SYSTEM.render()

    assert "# Expected Result" in result
    assert "Summary of the implementation" in result
    assert "Paths of created and modified files" in result
    assert "Description of each created or modified file" in result
    assert "Additional implementation details and relevant observations" in result


def test_implementer_user_template_renders_task_goal() -> None:
    result = IMPLEMENTER_USER_TEMPLATE.render(
        task=SimpleNamespace(
            goal="Implement product retrieval.",
            participants=[],
            sequence="ProductService -> ProductRepository",
        ),
        current_participant=SimpleNamespace(
            fqn="shop.repositories.ProductRepository",
            role="Repository",
            interface="def get(product_id: int) -> dict | None: ...",
        ),
        constitution="Use SQLite and plain dictionaries.",
        results=SimpleNamespace(RESEARCHER=None),
        skills=[],
    )

    assert "# Implementation Specification" in result
    assert "## Goal" in result
    assert "Implement product retrieval." in result


def test_implementer_user_template_renders_current_participant() -> None:
    result = IMPLEMENTER_USER_TEMPLATE.render(
        task=SimpleNamespace(
            goal="Implement product retrieval.",
            participants=[],
            sequence="",
        ),
        current_participant=SimpleNamespace(
            fqn="shop.repositories.ProductRepository",
            role="Repository",
            interface="def get(product_id: int) -> dict | None: ...",
        ),
        constitution="",
        results=SimpleNamespace(RESEARCHER=None),
        skills=[],
    )

    assert "## Current Participant" in result
    assert "### `shop.repositories.ProductRepository`" in result
    assert "Role: `Repository`" in result
    assert "#### Interface" in result
    assert "def get(product_id: int) -> dict | None: ..." in result


def test_implementer_user_template_renders_related_participants() -> None:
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
        SimpleNamespace(
            fqn="shop.api.ProductAPI",
            role="API",
            interface="def get(product_id: int) -> dict: ...",
        ),
    ]

    result = IMPLEMENTER_USER_TEMPLATE.render(
        task=SimpleNamespace(
            goal="Implement product retrieval.",
            participants=participants,
            sequence="ProductAPI -> ProductService -> ProductRepository",
        ),
        current_participant=participants[1],
        constitution="",
        results=SimpleNamespace(RESEARCHER=None),
        skills=[],
    )

    assert "### `shop.repositories.ProductRepository`" in result
    assert "### `shop.api.ProductAPI`" in result
    assert "def get(product_id: int) -> dict | None: ..." in result
    assert "def get(product_id: int) -> dict: ..." in result

    assert "### `shop.services.ProductService`" in result
    assert result.count("### `shop.services.ProductService`") == 1


def test_implementer_user_template_excludes_current_participant_from_related() -> None:
    participant = SimpleNamespace(
        fqn="shop.services.ProductService",
        role="Service",
        interface="def get_product(product_id: int) -> dict: ...",
    )

    result = IMPLEMENTER_USER_TEMPLATE.render(
        task=SimpleNamespace(
            goal="Implement product retrieval.",
            participants=[participant],
            sequence="",
        ),
        current_participant=participant,
        constitution="",
        results=SimpleNamespace(RESEARCHER=None),
        skills=[],
    )

    assert result.count("shop.services.ProductService") == 1
    assert "## Current Participant" in result
    assert "## Related Participants" in result


def test_implementer_user_template_renders_sequence() -> None:
    sequence = "ProductAPI -> ProductService -> ProductRepository"

    result = IMPLEMENTER_USER_TEMPLATE.render(
        task=SimpleNamespace(
            goal="Implement product retrieval.",
            participants=[],
            sequence=sequence,
        ),
        current_participant=SimpleNamespace(
            fqn="shop.services.ProductService",
            role="Service",
            interface="def get_product(product_id: int) -> dict: ...",
        ),
        constitution="",
        results=SimpleNamespace(RESEARCHER=None),
        skills=[],
    )

    assert "## Sequence" in result
    assert sequence in result


def test_implementer_user_template_renders_constitution() -> None:
    constitution = "Use dependency injection and repository protocols."

    result = IMPLEMENTER_USER_TEMPLATE.render(
        task=SimpleNamespace(
            goal="Implement product retrieval.",
            participants=[],
            sequence="",
        ),
        current_participant=SimpleNamespace(
            fqn="shop.services.ProductService",
            role="Service",
            interface="def get_product(product_id: int) -> dict: ...",
        ),
        constitution=constitution,
        results=SimpleNamespace(RESEARCHER=None),
        skills=[],
    )

    assert "## Project Constitution" in result
    assert constitution in result


def test_implementer_user_template_renders_research_report() -> None:
    research = {
        "files": ["shop/repositories/product.py"],
        "dependencies": ["sqlite3"],
    }

    result = IMPLEMENTER_USER_TEMPLATE.render(
        task=SimpleNamespace(
            goal="Implement product retrieval.",
            participants=[],
            sequence="",
        ),
        current_participant=SimpleNamespace(
            fqn="shop.repositories.ProductRepository",
            role="Repository",
            interface="def get(product_id: int) -> dict | None: ...",
        ),
        constitution="",
        results=SimpleNamespace(RESEARCHER=research),
        skills=[],
    )

    rendered_research = json.loads(
        result.split("## Research Report", maxsplit=1)[1].split("## Available Skills", maxsplit=1)[0]
    )

    assert rendered_research == research


def test_implementer_user_template_renders_empty_research_report() -> None:
    result = IMPLEMENTER_USER_TEMPLATE.render(
        task=SimpleNamespace(
            goal="Implement product retrieval.",
            participants=[],
            sequence="",
        ),
        current_participant=SimpleNamespace(
            fqn="shop.repositories.ProductRepository",
            role="Repository",
            interface="def get(product_id: int) -> dict | None: ...",
        ),
        constitution="",
        results=SimpleNamespace(RESEARCHER={}),
        skills=[],
    )

    assert "_ (none) _" in result


def test_implementer_user_template_renders_skills() -> None:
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

    result = IMPLEMENTER_USER_TEMPLATE.render(
        task=SimpleNamespace(
            goal="Implement product retrieval.",
            participants=[],
            sequence="",
        ),
        current_participant=SimpleNamespace(
            fqn="shop.repositories.ProductRepository",
            role="Repository",
            interface="def get(product_id: int) -> dict | None: ...",
        ),
        constitution="",
        results=SimpleNamespace(RESEARCHER=None),
        skills=skills,
    )

    rendered_skills = json.loads(result.split("## Available Skills", maxsplit=1)[1])

    assert rendered_skills == skills


def test_implementer_user_template_renders_empty_skills() -> None:
    result = IMPLEMENTER_USER_TEMPLATE.render(
        task=SimpleNamespace(
            goal="Implement product retrieval.",
            participants=[],
            sequence="",
        ),
        current_participant=SimpleNamespace(
            fqn="shop.repositories.ProductRepository",
            role="Repository",
            interface="def get(product_id: int) -> dict | None: ...",
        ),
        constitution="",
        results=SimpleNamespace(RESEARCHER=None),
        skills=[],
    )

    assert "_ (none) _" in result


def test_implementer_final_contains_json_structure() -> None:
    result = IMPLEMENTER_FINAL.render()

    assert "# Implementation Report" in result
    assert "Return the implementation results as a JSON object" in result
    assert '"summary"' in result
    assert '"files"' in result
    assert '"notes"' in result
    assert "Return the completed JSON object." in result


def test_implementer_final_defines_file_fields() -> None:
    result = IMPLEMENTER_FINAL.render()

    assert '"path": "Path relative to the project workspace"' in result
    assert '"description": "Description of the file and its purpose."' in result


def test_implementer_final_defines_notes() -> None:
    result = IMPLEMENTER_FINAL.render()

    assert '"notes": [' in result
    assert '"Additional implementation details and observations."' in result
