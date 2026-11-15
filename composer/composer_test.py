from __future__ import annotations

from composer.composer import Composer


def test_compose_empty_specification() -> None:
    specification = {
        "name": "User Management",
        "children": [],
    }

    assert Composer().compose(specification) == "# User Management\n"


def test_compose_single_component_with_field() -> None:
    specification = {
        "name": "User Management",
        "children": [
            {
                "id": "authentication",
                "type": "component",
                "name": "Authentication",
                "approved": True,
                "children": [
                    {
                        "id": "requirements",
                        "type": "field",
                        "name": "Requirements",
                        "approved": True,
                        "children": [],
                        "value": {"content": "Users can sign in."},
                    },
                ],
            },
        ],
    }

    assert Composer().compose(specification) == ("# User Management\n\n## Authentication\n\nUsers can sign in.\n\n")


def test_compose_nested_components() -> None:
    specification = {
        "name": "User Management",
        "children": [
            {
                "id": "authentication",
                "type": "component",
                "name": "Authentication",
                "approved": True,
                "children": [
                    {
                        "id": "login",
                        "type": "component",
                        "name": "Login",
                        "approved": True,
                        "children": [
                            {
                                "id": "requirements",
                                "type": "field",
                                "name": "Requirements",
                                "approved": True,
                                "children": [],
                                "value": {"content": "Users can log in."},
                            },
                        ],
                    },
                ],
            },
        ],
    }

    assert Composer().compose(specification) == (
        "# User Management\n\n## Authentication\n\n### Login\n\nUsers can log in.\n\n\n"
    )


def test_compose_multiple_components_in_order() -> None:
    specification = {
        "name": "User Management",
        "children": [
            {
                "id": "authentication",
                "type": "component",
                "name": "Authentication",
                "approved": True,
                "children": [
                    {
                        "id": "login",
                        "type": "field",
                        "name": "Login",
                        "approved": True,
                        "children": [],
                        "value": {"content": "Login requirements."},
                    },
                ],
            },
            {
                "id": "authorization",
                "type": "component",
                "name": "Authorization",
                "approved": True,
                "children": [
                    {
                        "id": "roles",
                        "type": "field",
                        "name": "Roles",
                        "approved": True,
                        "children": [],
                        "value": {"content": "Role requirements."},
                    },
                ],
            },
        ],
    }

    assert Composer().compose(specification) == (
        "# User Management\n\n## Authentication\n\nLogin requirements.\n\n\n## Authorization\n\nRole requirements.\n\n"
    )


def test_compose_multiple_fields_in_order() -> None:
    specification = {
        "name": "User Management",
        "children": [
            {
                "id": "authentication",
                "type": "component",
                "name": "Authentication",
                "approved": True,
                "children": [
                    {
                        "id": "login",
                        "type": "field",
                        "name": "Login",
                        "approved": True,
                        "children": [],
                        "value": {"content": "Login requirements."},
                    },
                    {
                        "id": "logout",
                        "type": "field",
                        "name": "Logout",
                        "approved": True,
                        "children": [],
                        "value": {"content": "Logout requirements."},
                    },
                ],
            },
        ],
    }

    assert Composer().compose(specification) == (
        "# User Management\n\n## Authentication\n\nLogin requirements.\n\nLogout requirements.\n\n"
    )


def test_compose_ignores_unapproved_component() -> None:
    specification = {
        "name": "User Management",
        "children": [
            {
                "id": "authentication",
                "type": "component",
                "name": "Authentication",
                "approved": False,
                "children": [
                    {
                        "id": "login",
                        "type": "field",
                        "name": "Login",
                        "approved": True,
                        "children": [],
                        "value": {"content": "Must not appear."},
                    },
                ],
            },
        ],
    }

    assert Composer().compose(specification) == "# User Management\n"


def test_compose_ignores_unapproved_field() -> None:
    specification = {
        "name": "User Management",
        "children": [
            {
                "id": "authentication",
                "type": "component",
                "name": "Authentication",
                "approved": True,
                "children": [
                    {
                        "id": "login",
                        "type": "field",
                        "name": "Login",
                        "approved": False,
                        "children": [],
                        "value": {"content": "Must not appear."},
                    },
                ],
            },
        ],
    }

    assert Composer().compose(specification) == ("# User Management\n\n## Authentication\n\n")


def test_compose_ignores_unapproved_nested_component() -> None:
    specification = {
        "name": "User Management",
        "children": [
            {
                "id": "authentication",
                "type": "component",
                "name": "Authentication",
                "approved": True,
                "children": [
                    {
                        "id": "login",
                        "type": "component",
                        "name": "Login",
                        "approved": False,
                        "children": [
                            {
                                "id": "requirements",
                                "type": "field",
                                "name": "Requirements",
                                "approved": True,
                                "children": [],
                                "value": {"content": "Must not appear."},
                            },
                        ],
                    },
                ],
            },
        ],
    }

    assert Composer().compose(specification) == ("# User Management\n\n## Authentication\n\n")


def test_compose_ignores_empty_field_content() -> None:
    specification = {
        "name": "User Management",
        "children": [
            {
                "id": "authentication",
                "type": "component",
                "name": "Authentication",
                "approved": True,
                "children": [
                    {
                        "id": "requirements",
                        "type": "field",
                        "name": "Requirements",
                        "approved": True,
                        "children": [],
                        "value": {"content": ""},
                    },
                ],
            },
        ],
    }

    assert Composer().compose(specification) == ("# User Management\n\n## Authentication\n\n")


def test_compose_preserves_field_content() -> None:
    content = "## Custom heading\n\n- First requirement\n- Second requirement"

    specification = {
        "name": "User Management",
        "children": [
            {
                "id": "requirements",
                "type": "field",
                "name": "Requirements",
                "approved": True,
                "children": [],
                "value": {"content": content},
            },
        ],
    }

    assert Composer().compose(specification) == (f"# User Management\n\n{content}\n")


def test_compose_ignores_unknown_node_type() -> None:
    specification = {
        "name": "User Management",
        "children": [
            {
                "id": "unknown",
                "type": "unknown",
                "name": "Unknown",
                "approved": True,
                "children": [],
            },
        ],
    }

    assert Composer().compose(specification) == "# User Management\n"


def test_compose_preserves_component_depth() -> None:
    specification = {
        "name": "User Management",
        "children": [
            {
                "id": "system",
                "type": "component",
                "name": "System",
                "approved": True,
                "children": [
                    {
                        "id": "authentication",
                        "type": "component",
                        "name": "Authentication",
                        "approved": True,
                        "children": [
                            {
                                "id": "login",
                                "type": "component",
                                "name": "Login",
                                "approved": True,
                                "children": [
                                    {
                                        "id": "requirements",
                                        "type": "field",
                                        "name": "Requirements",
                                        "approved": True,
                                        "children": [],
                                        "value": {
                                            "content": "Login requirements.",
                                        },
                                    },
                                ],
                            },
                        ],
                    },
                ],
            },
        ],
    }

    assert Composer().compose(specification) == (
        "# User Management\n\n## System\n\n### Authentication\n\n#### Login\n\nLogin requirements.\n\n\n\n"
    )
