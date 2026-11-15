from __future__ import annotations

import json
from types import SimpleNamespace

from internal.templates.fixer import (
    FIXER_FINAL,
    FIXER_SYSTEM,
    FIXER_USER_TEMPLATE,
)


def test_fixer_system_contains_role_and_goal() -> None:
    result = FIXER_SYSTEM.render()

    assert "# Role" in result
    assert "Senior Software Developer" in result
    assert "# Goal" in result
    assert "Analyze the test results" in result
    assert "fix the implementation or tests" in result


def test_fixer_system_contains_fixing_data() -> None:
    result = FIXER_SYSTEM.render()

    assert "# Fixing Data" in result

    for field in (
        "current_participant",
        "current_gherkin",
        "implementation_files",
        "test_files",
        "test_results",
        "skills",
    ):
        assert f"`{field}`" in result


def test_fixer_system_contains_fixing_approach() -> None:
    result = FIXER_SYSTEM.render()

    assert "# Fixing Approach" in result
    assert "Analyze the current participant interface" in result
    assert "Understand the current Gherkin scenario" in result
    assert "Examine the implementation and test files" in result
    assert "Analyze the test results" in result
    assert "Determine whether each failure originates in the implementation or the tests" in result
    assert "Follow the relevant skills" in result
    assert "Verify that the corrections address the reported failures" in result
    assert "Report every created or modified file" in result


def test_fixer_system_contains_expected_result() -> None:
    result = FIXER_SYSTEM.render()

    assert "# Expected Result" in result
    assert "Summary of the fixes" in result
    assert "Paths of created and modified files" in result
    assert "Description of each created or modified file" in result
    assert "Additional fixing details and observations" in result


def test_fixer_user_template_renders_current_participant() -> None:
    participant = SimpleNamespace(
        fqn="shop.repositories.ProductRepository",
        role="Repository",
        interface="class ProductRepository:\n    def get(self, product_id: int) -> dict | None: ...",
    )

    result = FIXER_USER_TEMPLATE.render(
        current_participant=participant,
        current_gherkin=SimpleNamespace(
            name="Retrieve product",
            fqns=[],
            gherkin=SimpleNamespace(
                given=[],
                when=[],
                then=[],
            ),
        ),
        implementation_files=[],
        test_files=[],
        test_results=[],
        skills=[],
    )

    assert "# Current Participant" in result
    assert "## `shop.repositories.ProductRepository`" in result
    assert "Role: `Repository`" in result
    assert "class ProductRepository:" in result
    assert "def get(self, product_id: int) -> dict | None: ..." in result


def test_fixer_user_template_renders_gherkin_scenario() -> None:
    current_gherkin = SimpleNamespace(
        name="Retrieve product",
        fqns=[
            "shop.repositories.ProductRepository",
            "shop.services.ProductService",
        ],
        gherkin=SimpleNamespace(
            given=["A product exists in the repository."],
            when=["The service retrieves the product by its ID."],
            then=["The product dictionary is returned."],
        ),
    )

    result = FIXER_USER_TEMPLATE.render(
        current_participant=SimpleNamespace(
            fqn="shop.repositories.ProductRepository",
            role="Repository",
            interface="def get(product_id: int) -> dict | None: ...",
        ),
        current_gherkin=current_gherkin,
        implementation_files=[],
        test_files=[],
        test_results=[],
        skills=[],
    )

    assert "# Current Gherkin Scenario" in result
    assert "## Retrieve product" in result

    assert "- `shop.repositories.ProductRepository`" in result
    assert "- `shop.services.ProductService`" in result

    assert "### Given" in result
    assert "- A product exists in the repository." in result

    assert "### When" in result
    assert "- The service retrieves the product by its ID." in result

    assert "### Then" in result
    assert "- The product dictionary is returned." in result


def test_fixer_user_template_renders_multiple_gherkin_steps() -> None:
    current_gherkin = SimpleNamespace(
        name="Validate checkout",
        fqns=["shop.services.CheckoutService"],
        gherkin=SimpleNamespace(
            given=["The cart is empty.", "The customer exists."],
            when=["The checkout is submitted.", "The service validates the cart."],
            then=["A validation error is raised.", "No repository is called."],
        ),
    )

    result = FIXER_USER_TEMPLATE.render(
        current_participant=SimpleNamespace(
            fqn="shop.services.CheckoutService",
            role="Service",
            interface="def checkout(lines: list) -> dict: ...",
        ),
        current_gherkin=current_gherkin,
        implementation_files=[],
        test_files=[],
        test_results=[],
        skills=[],
    )

    assert "- The cart is empty." in result
    assert "- The customer exists." in result
    assert "- The checkout is submitted." in result
    assert "- The service validates the cart." in result
    assert "- A validation error is raised." in result
    assert "- No repository is called." in result


def test_fixer_user_template_renders_implementation_files() -> None:
    implementation_files = [
        {
            "path": "shop/repositories/product.py",
            "content": "class ProductRepository:\n    pass",
        }
    ]

    result = FIXER_USER_TEMPLATE.render(
        current_participant=SimpleNamespace(
            fqn="shop.repositories.ProductRepository",
            role="Repository",
            interface="def get(product_id: int) -> dict | None: ...",
        ),
        current_gherkin=SimpleNamespace(
            name="Retrieve product",
            fqns=[],
            gherkin=SimpleNamespace(given=[], when=[], then=[]),
        ),
        implementation_files=implementation_files,
        test_files=[],
        test_results=[],
        skills=[],
    )

    rendered_files = json.loads(
        result.split("# Implementation Files", maxsplit=1)[1].split("# Test Files", maxsplit=1)[0]
    )

    assert rendered_files == implementation_files


def test_fixer_user_template_renders_test_files() -> None:
    test_files = [
        {
            "path": "tests/test_product.py",
            "content": "def test_get():\n    assert True",
        }
    ]

    result = FIXER_USER_TEMPLATE.render(
        current_participant=SimpleNamespace(
            fqn="shop.repositories.ProductRepository",
            role="Repository",
            interface="def get(product_id: int) -> dict | None: ...",
        ),
        current_gherkin=SimpleNamespace(
            name="Retrieve product",
            fqns=[],
            gherkin=SimpleNamespace(given=[], when=[], then=[]),
        ),
        implementation_files=[],
        test_files=test_files,
        test_results=[],
        skills=[],
    )

    rendered_files = json.loads(result.split("# Test Files", maxsplit=1)[1].split("# Test Results", maxsplit=1)[0])

    assert rendered_files == test_files


def test_fixer_user_template_renders_test_results() -> None:
    test_results = [
        {
            "test": "test_get",
            "status": "failed",
            "error": "AssertionError",
        }
    ]

    result = FIXER_USER_TEMPLATE.render(
        current_participant=SimpleNamespace(
            fqn="shop.repositories.ProductRepository",
            role="Repository",
            interface="def get(product_id: int) -> dict | None: ...",
        ),
        current_gherkin=SimpleNamespace(
            name="Retrieve product",
            fqns=[],
            gherkin=SimpleNamespace(given=[], when=[], then=[]),
        ),
        implementation_files=[],
        test_files=[],
        test_results=test_results,
        skills=[],
    )

    rendered_results = json.loads(
        result.split("# Test Results", maxsplit=1)[1].split("# Available Skills", maxsplit=1)[0]
    )

    assert rendered_results == test_results


def test_fixer_user_template_renders_skills() -> None:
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

    result = FIXER_USER_TEMPLATE.render(
        current_participant=SimpleNamespace(
            fqn="shop.repositories.ProductRepository",
            role="Repository",
            interface="def get(product_id: int) -> dict | None: ...",
        ),
        current_gherkin=SimpleNamespace(
            name="Retrieve product",
            fqns=[],
            gherkin=SimpleNamespace(given=[], when=[], then=[]),
        ),
        implementation_files=[],
        test_files=[],
        test_results=[],
        skills=skills,
    )

    rendered_skills = json.loads(result.split("# Available Skills", maxsplit=1)[1])

    assert rendered_skills == skills


def test_fixer_user_template_renders_empty_collections() -> None:
    result = FIXER_USER_TEMPLATE.render(
        current_participant=SimpleNamespace(
            fqn="shop.repositories.ProductRepository",
            role="Repository",
            interface="def get(product_id: int) -> dict | None: ...",
        ),
        current_gherkin=SimpleNamespace(
            name="Retrieve product",
            fqns=[],
            gherkin=SimpleNamespace(given=[], when=[], then=[]),
        ),
        implementation_files=[],
        test_files=[],
        test_results=[],
        skills=[],
    )

    assert result.count("_ (none) _") == 4


def test_fixer_final_contains_json_structure() -> None:
    result = FIXER_FINAL.render()

    assert "# Fix Report" in result
    assert "Return the fixing results as a JSON object" in result
    assert '"summary"' in result
    assert '"files"' in result
    assert '"notes"' in result
    assert "Return the completed JSON object." in result


def test_fixer_final_defines_file_fields() -> None:
    result = FIXER_FINAL.render()

    assert '"path": "Path relative to the project workspace."' in result
    assert '"description": "Description of the file and the applied changes."' in result


def test_fixer_final_defines_notes_as_list() -> None:
    result = FIXER_FINAL.render()

    assert '"notes": [' in result
    assert '"Additional fixing details and observations."' in result
