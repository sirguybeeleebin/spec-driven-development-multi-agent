from copy import deepcopy

import pytest

from configurator.configurator import Configurator


@pytest.fixture
def config() -> dict:
    return {
        "type": "component",
        "children": [
            {
                "name": {
                    "type": "field",
                    "widget": "input",
                    "required": True,
                },
            },
            {
                "context": {
                    "type": "component",
                    "children": [
                        {
                            "people": {
                                "type": "component",
                                "multiple": True,
                                "children": [
                                    {
                                        "person": {
                                            "type": "component",
                                            "children": [
                                                {
                                                    "name": {
                                                        "type": "field",
                                                        "widget": "input",
                                                    },
                                                },
                                            ],
                                        },
                                    },
                                ],
                            },
                        },
                    ],
                },
            },
        ],
    }


@pytest.fixture
def configurator(config: dict) -> Configurator:
    return Configurator(config)


def test_init_copies_config(config: dict) -> None:
    original = deepcopy(config)

    configurator = Configurator(config)

    config["children"].clear()

    assert configurator.config == original


def test_get_definition_returns_root(
    configurator: Configurator,
    config: dict,
) -> None:
    assert configurator.get_definition("") == config


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        (
            "name",
            {
                "type": "field",
                "widget": "input",
                "required": True,
            },
        ),
        (
            "context",
            {
                "type": "component",
                "children": [
                    {
                        "people": {
                            "type": "component",
                            "multiple": True,
                            "children": [
                                {
                                    "person": {
                                        "type": "component",
                                        "children": [
                                            {
                                                "name": {
                                                    "type": "field",
                                                    "widget": "input",
                                                },
                                            },
                                        ],
                                    },
                                },
                            ],
                        },
                    },
                ],
            },
        ),
        (
            "context.people",
            {
                "type": "component",
                "multiple": True,
                "children": [
                    {
                        "person": {
                            "type": "component",
                            "children": [
                                {
                                    "name": {
                                        "type": "field",
                                        "widget": "input",
                                    },
                                },
                            ],
                        },
                    },
                ],
            },
        ),
        (
            "context.people.person",
            {
                "type": "component",
                "children": [
                    {
                        "name": {
                            "type": "field",
                            "widget": "input",
                        },
                    },
                ],
            },
        ),
        (
            "context.people.person.name",
            {
                "type": "field",
                "widget": "input",
            },
        ),
    ],
)
def test_get_definition_returns_nested_definition(
    configurator: Configurator,
    path: str,
    expected: dict,
) -> None:
    assert configurator.get_definition(path) == expected


def test_get_definition_returns_copy(
    configurator: Configurator,
) -> None:
    result = configurator.get_definition("name")
    result["widget"] = "textarea"

    assert configurator.get_definition("name")["widget"] == "input"


def test_get_definition_returns_deep_copy(
    configurator: Configurator,
) -> None:
    result = configurator.get_definition("context")
    result["children"].clear()

    assert configurator.get_definition("context")["children"]


def test_get_definition_returns_independent_nested_copy(
    configurator: Configurator,
) -> None:
    result = configurator.get_definition("context.people")

    result["children"][0]["person"]["children"].clear()

    definition = configurator.get_definition("context.people")

    assert definition["children"][0]["person"]["children"]


@pytest.mark.parametrize(
    "path",
    [
        "unknown",
        "context.unknown",
        "context.people.person.unknown",
    ],
)
def test_get_definition_raises_key_error_for_unknown_path(
    configurator: Configurator,
    path: str,
) -> None:
    with pytest.raises(KeyError, match="Definition not found"):
        configurator.get_definition(path)


def test_get_children_returns_root_children(
    configurator: Configurator,
) -> None:
    assert configurator.get_children("") == {
        "name": {
            "type": "field",
            "widget": "input",
            "required": True,
        },
        "context": {
            "type": "component",
            "children": [
                {
                    "people": {
                        "type": "component",
                        "multiple": True,
                        "children": [
                            {
                                "person": {
                                    "type": "component",
                                    "children": [
                                        {
                                            "name": {
                                                "type": "field",
                                                "widget": "input",
                                            },
                                        },
                                    ],
                                },
                            },
                        ],
                    },
                },
            ],
        },
    }


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        (
            "context",
            {
                "people": {
                    "type": "component",
                    "multiple": True,
                    "children": [
                        {
                            "person": {
                                "type": "component",
                                "children": [
                                    {
                                        "name": {
                                            "type": "field",
                                            "widget": "input",
                                        },
                                    },
                                ],
                            },
                        },
                    ],
                },
            },
        ),
        (
            "context.people",
            {
                "person": {
                    "type": "component",
                    "children": [
                        {
                            "name": {
                                "type": "field",
                                "widget": "input",
                            },
                        },
                    ],
                },
            },
        ),
        (
            "context.people.person",
            {
                "name": {
                    "type": "field",
                    "widget": "input",
                },
            },
        ),
        (
            "context.people.person.name",
            {},
        ),
    ],
)
def test_get_children_returns_nested_children(
    configurator: Configurator,
    path: str,
    expected: dict[str, dict],
) -> None:
    assert configurator.get_children(path) == expected


def test_get_children_returns_copies(
    configurator: Configurator,
) -> None:
    result = configurator.get_children("")
    result["name"]["widget"] = "textarea"

    assert configurator.get_children("")["name"]["widget"] == "input"


def test_get_children_returns_deep_copies(
    configurator: Configurator,
) -> None:
    result = configurator.get_children("context")
    result["people"]["children"].clear()

    assert configurator.get_children("context")["people"]["children"]


def test_get_children_returns_independent_nested_copies(
    configurator: Configurator,
) -> None:
    result = configurator.get_children("context")

    result["people"]["children"][0]["person"]["children"].clear()

    children = configurator.get_children("context")

    assert children["people"]["children"][0]["person"]["children"]


def test_get_children_returns_empty_dict_for_leaf(
    configurator: Configurator,
) -> None:
    assert configurator.get_children("context.people.person.name") == {}


def test_get_definition_raises_value_error_for_invalid_child_definition() -> None:
    configurator = Configurator(
        {
            "type": "component",
            "children": [
                {
                    "name": {
                        "type": "field",
                    },
                    "description": {
                        "type": "field",
                    },
                },
            ],
        },
    )

    with pytest.raises(
        ValueError,
        match="Child definition must contain exactly one entry",
    ):
        configurator.get_definition("name")


def test_get_definition_raises_value_error_for_invalid_nested_child_definition() -> None:
    configurator = Configurator(
        {
            "type": "component",
            "children": [
                {
                    "context": {
                        "type": "component",
                        "children": [
                            {
                                "name": {
                                    "type": "field",
                                },
                                "description": {
                                    "type": "field",
                                },
                            },
                        ],
                    },
                },
            ],
        },
    )

    with pytest.raises(
        ValueError,
        match="Child definition must contain exactly one entry",
    ):
        configurator.get_definition("context.name")


def test_get_children_raises_value_error_for_invalid_child_definition() -> None:
    configurator = Configurator(
        {
            "type": "component",
            "children": [
                {
                    "name": {
                        "type": "field",
                    },
                },
                {
                    "description": {
                        "type": "field",
                    },
                    "context": {
                        "type": "component",
                    },
                },
            ],
        },
    )

    with pytest.raises(
        ValueError,
        match="Child definition must contain exactly one entry",
    ):
        configurator.get_children("")


def test_get_children_raises_value_error_for_invalid_nested_child_definition() -> None:
    configurator = Configurator(
        {
            "type": "component",
            "children": [
                {
                    "context": {
                        "type": "component",
                        "children": [
                            {
                                "name": {
                                    "type": "field",
                                },
                                "description": {
                                    "type": "field",
                                },
                            },
                        ],
                    },
                },
            ],
        },
    )

    with pytest.raises(
        ValueError,
        match="Child definition must contain exactly one entry",
    ):
        configurator.get_children("context")
