from __future__ import annotations

import json
from types import SimpleNamespace

from internal.templates.tester import (
    TESTER_FINAL,
    TESTER_SYSTEM,
    TESTER_USER_TEMPLATE,
)


def test_tester_system_contains_role_and_goal() -> None:
    result = TESTER_SYSTEM.render()

    assert "# Role" in result
    assert "Senior Software Developer" in result
    assert "# Goal" in result
    assert "Create tests for the current Gherkin scenario" in result
    assert "Given, When, and Then steps" in result


def test_tester_system_contains_testing_data() -> None:
    result = TESTER_SYSTEM.render()

    assert "# Testing Data" in result

    for field in (
        "current_gherkin",
        "task.goal",
        "task.participants",
        "task.sequence",
        "skills",
    ):
        assert f"`{field}`" in result


def test_tester_system_contains_testing_approach() -> None:
    result = TESTER_SYSTEM.render()

    assert "# Testing Approach" in result
    assert "Analyze the current Gherkin scenario" in result
    assert "Identify the participants involved in the scenario" in result
    assert "Examine the interfaces of those participants" in result
    assert "Analyze the expected interactions between participants" in result
    assert "Derive test cases from the Given, When, and Then steps" in result
    assert "Create tests following the project's existing testing conventions" in result
    assert "Report every created or modified test file" in result


def test_tester_system_contains_expected_result() -> None:
    result = TESTER_SYSTEM.render()

    assert "# Expected Result" in result
    assert "Summary of the tests created" in result
    assert "Paths of created and modified test files" in result
    assert "Description of each created or modified test file" in result
    assert "Additional testing details and observations" in result


def test_tester_user_template_renders_task_goal() -> None:
    result = TESTER_USER_TEMPLATE.render(
        task=SimpleNamespace(
            goal="Implement product retrieval.",
            participants=[],
            sequence="ProductService -> ProductRepository",
        ),
        current_gherkin=SimpleNamespace(
            name="Retrieve product",
            fqns=[],
            gherkin=SimpleNamespace(
                given=[],
                when=[],
                then=[],
            ),
        ),
        skills=[],
    )

    assert "# Task Goal" in result
    assert "Implement product retrieval." in result


def test_tester_user_template_renders_gherkin_scenario() -> None:
    current_gherkin = SimpleNamespace(
        name="Retrieve product",
        fqns=[
            "shop.services.ProductService",
            "shop.repositories.ProductRepository",
        ],
        gherkin=SimpleNamespace(
            given=["A product exists in the repository."],
            when=["The service retrieves the product by its ID."],
            then=["The product dictionary is returned."],
        ),
    )

    result = TESTER_USER_TEMPLATE.render(
        task=SimpleNamespace(
            goal="Implement product retrieval.",
            participants=[],
            sequence="",
        ),
        current_gherkin=current_gherkin,
        skills=[],
    )

    assert "# Current Gherkin Scenario" in result
    assert "## Retrieve product" in result

    assert "- `shop.services.ProductService`" in result
    assert "- `shop.repositories.ProductRepository`" in result

    assert "### Given" in result
    assert "- A product exists in the repository." in result

    assert "### When" in result
    assert "- The service retrieves the product by its ID." in result

    assert "### Then" in result
    assert "- The product dictionary is returned." in result


def test_tester_user_template_renders_multiple_gherkin_steps() -> None:
    current_gherkin = SimpleNamespace(
        name="Validate checkout",
        fqns=["shop.services.CheckoutService"],
        gherkin=SimpleNamespace(
            given=["The cart is empty.", "The customer exists."],
            when=["The checkout is submitted.", "The cart is validated."],
            then=["A validation error is raised.", "No repository is called."],
        ),
    )

    result = TESTER_USER_TEMPLATE.render(
        task=SimpleNamespace(
            goal="Implement checkout.",
            participants=[],
            sequence="",
        ),
        current_gherkin=current_gherkin,
        skills=[],
    )

    assert "- The cart is empty." in result
    assert "- The customer exists." in result
    assert "- The checkout is submitted." in result
    assert "- The cart is validated." in result
    assert "- A validation error is raised." in result
    assert "- No repository is called." in result


def test_tester_user_template_renders_only_scenario_participant_interfaces() -> None:
    participants = [
        SimpleNamespace(
            fqn="shop.services.ProductService",
            role="Service",
            interface="def get_product(product_id: int) -> dict: ...",
        ),
        SimpleNamespace(
            fqn="shop.repositories.ProductRepository",
            role="Repository",
            interface="def get(product_id: int) -> dict | None: ...",
        ),
        SimpleNamespace(
            fqn="shop.api.OrderAPI",
            role="API",
            interface="def create_order() -> dict: ...",
        ),
    ]

    current_gherkin = SimpleNamespace(
        name="Retrieve product",
        fqns=[
            "shop.services.ProductService",
            "shop.repositories.ProductRepository",
        ],
        gherkin=SimpleNamespace(
            given=[],
            when=[],
            then=[],
        ),
    )

    result = TESTER_USER_TEMPLATE.render(
        task=SimpleNamespace(
            goal="Implement product retrieval.",
            participants=participants,
            sequence="",
        ),
        current_gherkin=current_gherkin,
        skills=[],
    )

    assert "## `shop.services.ProductService`" in result
    assert "## `shop.repositories.ProductRepository`" in result

    assert "def get_product(product_id: int) -> dict: ..." in result
    assert "def get(product_id: int) -> dict | None: ..." in result

    assert "shop.api.OrderAPI" not in result
    assert "def create_order() -> dict: ..." not in result


def test_tester_user_template_renders_participant_roles() -> None:
    participant = SimpleNamespace(
        fqn="shop.services.ProductService",
        role="Service",
        interface="def get_product(product_id: int) -> dict: ...",
    )

    result = TESTER_USER_TEMPLATE.render(
        task=SimpleNamespace(
            goal="Implement product retrieval.",
            participants=[participant],
            sequence="",
        ),
        current_gherkin=SimpleNamespace(
            name="Retrieve product",
            fqns=["shop.services.ProductService"],
            gherkin=SimpleNamespace(
                given=[],
                when=[],
                then=[],
            ),
        ),
        skills=[],
    )

    assert "Role: `Service`" in result
    assert "### Interface" in result
    assert participant.interface in result


def test_tester_user_template_renders_sequence() -> None:
    sequence = "ProductService -> ProductRepository"

    result = TESTER_USER_TEMPLATE.render(
        task=SimpleNamespace(
            goal="Implement product retrieval.",
            participants=[],
            sequence=sequence,
        ),
        current_gherkin=SimpleNamespace(
            name="Retrieve product",
            fqns=[],
            gherkin=SimpleNamespace(
                given=[],
                when=[],
                then=[],
            ),
        ),
        skills=[],
    )

    assert "# Sequence" in result
    assert sequence in result


def test_tester_user_template_renders_skills() -> None:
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

    result = TESTER_USER_TEMPLATE.render(
        task=SimpleNamespace(
            goal="Implement product retrieval.",
            participants=[],
            sequence="",
        ),
        current_gherkin=SimpleNamespace(
            name="Retrieve product",
            fqns=[],
            gherkin=SimpleNamespace(
                given=[],
                when=[],
                then=[],
            ),
        ),
        skills=skills,
    )

    rendered_skills = json.loads(result.split("# Available Skills", maxsplit=1)[1])

    assert rendered_skills == skills


def test_tester_user_template_renders_empty_skills() -> None:
    result = TESTER_USER_TEMPLATE.render(
        task=SimpleNamespace(
            goal="Implement product retrieval.",
            participants=[],
            sequence="",
        ),
        current_gherkin=SimpleNamespace(
            name="Retrieve product",
            fqns=[],
            gherkin=SimpleNamespace(
                given=[],
                when=[],
                then=[],
            ),
        ),
        skills=[],
    )

    assert "# Available Skills" in result
    assert "_ (none) _" in result


def test_tester_user_template_renders_empty_gherkin_steps() -> None:
    result = TESTER_USER_TEMPLATE.render(
        task=SimpleNamespace(
            goal="Implement product retrieval.",
            participants=[],
            sequence="",
        ),
        current_gherkin=SimpleNamespace(
            name="Retrieve product",
            fqns=[],
            gherkin=SimpleNamespace(
                given=[],
                when=[],
                then=[],
            ),
        ),
        skills=[],
    )

    assert "### Given" in result
    assert "### When" in result
    assert "### Then" in result


def test_tester_final_contains_json_structure() -> None:
    result = TESTER_FINAL.render()

    assert "# Test Report" in result
    assert "Return the test results as a JSON object" in result
    assert '"summary"' in result
    assert '"files"' in result
    assert '"notes"' in result
    assert "Return the completed JSON object." in result


def test_tester_final_defines_file_fields() -> None:
    result = TESTER_FINAL.render()

    assert '"path": "Path relative to the project workspace."' in result
    assert '"description": "Description of the test file and the behavior it verifies."' in result


def test_tester_final_defines_notes() -> None:
    result = TESTER_FINAL.render()

    assert '"notes": [' in result
    assert '"Additional testing details and observations."' in result
