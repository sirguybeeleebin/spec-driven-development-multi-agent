from __future__ import annotations

import pytest

from internal.composers.specification import SpecificationComposer


@pytest.fixture
def composer() -> SpecificationComposer:
    return SpecificationComposer()


def test_compose_returns_specification_name_as_heading(
    composer: SpecificationComposer,
) -> None:
    specification = {
        "name": "User Management",
        "children": [],
    }

    assert composer.compose(specification) == "# User Management\n"


def test_compose_renders_nested_containers_as_headings(
    composer: SpecificationComposer,
) -> None:
    specification = {
        "name": "User Management",
        "children": [
            {
                "name": "Requirements",
                "children": [
                    {
                        "name": "Functional",
                        "children": [],
                    },
                ],
            },
        ],
    }

    assert composer.compose(specification) == ("# User Management\n\n## Requirements\n\n### Functional\n")


def test_compose_renders_approved_leaf_values(
    composer: SpecificationComposer,
) -> None:
    specification = {
        "name": "User Management",
        "children": [
            {
                "name": "Goal",
                "value": "Implement user management.",
                "approved": True,
            },
        ],
    }

    assert composer.compose(specification) == ("# User Management\n\nImplement user management.\n")


def test_compose_skips_unapproved_leaf_values(
    composer: SpecificationComposer,
) -> None:
    specification = {
        "name": "User Management",
        "children": [
            {
                "name": "Goal",
                "value": "Implement user management.",
                "approved": False,
            },
        ],
    }

    assert composer.compose(specification) == "# User Management\n"


def test_compose_skips_leaf_without_approved_field(
    composer: SpecificationComposer,
) -> None:
    specification = {
        "name": "User Management",
        "children": [
            {
                "name": "Goal",
                "value": "Implement user management.",
            },
        ],
    }

    assert composer.compose(specification) == "# User Management\n"


def test_compose_preserves_leaf_order(
    composer: SpecificationComposer,
) -> None:
    specification = {
        "name": "User Management",
        "children": [
            {
                "name": "Goal",
                "value": "Implement user management.",
                "approved": True,
            },
            {
                "name": "Participants",
                "value": "UserService",
                "approved": True,
            },
            {
                "name": "Constraints",
                "value": "Use PostgreSQL.",
                "approved": True,
            },
        ],
    }

    assert composer.compose(specification) == (
        "# User Management\n\nImplement user management.\n\nUserService\n\nUse PostgreSQL.\n"
    )


def test_compose_preserves_nested_component_order(
    composer: SpecificationComposer,
) -> None:
    specification = {
        "name": "User Management",
        "children": [
            {
                "name": "Requirements",
                "children": [
                    {
                        "name": "Functional",
                        "children": [
                            {
                                "name": "Create user",
                                "value": "Users can register.",
                                "approved": True,
                            },
                            {
                                "name": "Delete user",
                                "value": "Users can delete their accounts.",
                                "approved": True,
                            },
                        ],
                    },
                    {
                        "name": "Non-functional",
                        "children": [
                            {
                                "name": "Performance",
                                "value": "Response time under 200 ms.",
                                "approved": True,
                            },
                        ],
                    },
                ],
            },
        ],
    }

    assert composer.compose(specification) == (
        "# User Management\n"
        "\n"
        "## Requirements\n"
        "\n"
        "### Functional\n"
        "\n"
        "Users can register.\n"
        "\n"
        "Users can delete their accounts.\n"
        "\n"
        "### Non-functional\n"
        "\n"
        "Response time under 200 ms.\n"
    )


def test_compose_skips_unapproved_leaves_but_keeps_container_headings(
    composer: SpecificationComposer,
) -> None:
    specification = {
        "name": "User Management",
        "children": [
            {
                "name": "Requirements",
                "children": [
                    {
                        "name": "Approved",
                        "value": "Users can register.",
                        "approved": True,
                    },
                    {
                        "name": "Pending",
                        "value": "Users can export their data.",
                        "approved": False,
                    },
                ],
            },
        ],
    }

    assert composer.compose(specification) == ("# User Management\n\n## Requirements\n\nUsers can register.\n")


def test_compose_renders_empty_approved_leaf_value(
    composer: SpecificationComposer,
) -> None:
    specification = {
        "name": "User Management",
        "children": [
            {
                "name": "Goal",
                "value": "",
                "approved": True,
            },
        ],
    }

    assert composer.compose(specification) == ("# User Management\n\n\n")


def test_compose_renders_leaf_without_value_as_empty_string(
    composer: SpecificationComposer,
) -> None:
    specification = {
        "name": "User Management",
        "children": [
            {
                "name": "Goal",
                "approved": True,
            },
        ],
    }

    assert composer.compose(specification) == ("# User Management\n\n\n")


def test_compose_handles_specification_without_children(
    composer: SpecificationComposer,
) -> None:
    specification = {
        "name": "User Management",
    }

    assert composer.compose(specification) == "# User Management\n"
