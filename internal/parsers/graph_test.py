import pytest

from internal.parsers.graph import parse_edges, parse_nodes


def test_parse_nodes_returns_nodes_from_edges():
    text = """\
graph LR
    products_repository --> order_lines_repository
    orders_repository --> order_lines_repository
    order_lines_repository --> checkout_service
"""

    assert parse_nodes(text) == [
        "products_repository",
        "order_lines_repository",
        "orders_repository",
        "checkout_service",
    ]


def test_parse_nodes_preserves_first_occurrence_order():
    text = """\
graph LR
    first --> second
    third --> first
    second --> fourth
"""

    assert parse_nodes(text) == [
        "first",
        "second",
        "third",
        "fourth",
    ]


def test_parse_nodes_supports_ids_starting_with_digits():
    text = """\
graph LR
    001_products_repository --> 003_order_lines_repository
    002_orders_repository --> 003_order_lines_repository
    003_order_lines_repository --> 004_checkout_service
"""

    assert parse_nodes(text) == [
        "001_products_repository",
        "003_order_lines_repository",
        "002_orders_repository",
        "004_checkout_service",
    ]


def test_parse_nodes_returns_empty_list_when_graph_has_no_edges():
    assert parse_nodes("graph LR") == []


def test_parse_nodes_returns_empty_list_for_empty_text():
    assert parse_nodes("") == []


def test_parse_edges_returns_all_edges():
    text = """\
graph LR
    products_repository --> order_lines_repository
    orders_repository --> order_lines_repository
    order_lines_repository --> checkout_service
"""

    assert parse_edges(text) == [
        ("products_repository", "order_lines_repository"),
        ("orders_repository", "order_lines_repository"),
        ("order_lines_repository", "checkout_service"),
    ]


def test_parse_edges_preserves_edge_order():
    text = """\
graph LR
    first --> second
    third --> fourth
    second --> fifth
"""

    assert parse_edges(text) == [
        ("first", "second"),
        ("third", "fourth"),
        ("second", "fifth"),
    ]


def test_parse_edges_supports_ids_starting_with_digits():
    text = """\
graph LR
    001_products_repository --> 003_order_lines_repository
    003_order_lines_repository --> 004_checkout_service
"""

    assert parse_edges(text) == [
        ("001_products_repository", "003_order_lines_repository"),
        ("003_order_lines_repository", "004_checkout_service"),
    ]


@pytest.mark.parametrize(
    "text",
    [
        "first --> second",
        "    first --> second",
        "first --> second    ",
        "\tfirst\t-->\tsecond\t",
    ],
)
def test_parse_edges_supports_whitespace(text):
    assert parse_edges(text) == [("first", "second")]


@pytest.mark.parametrize(
    "text",
    [
        "first->second",
        "first -- second",
        "first -->",
        "--> second",
        "first --> second extra",
        "first-node --> second",
        "first --> second-node",
    ],
)
def test_parse_edges_ignores_invalid_edges(text):
    assert parse_edges(text) == []


def test_parse_nodes_ignores_invalid_edges():
    text = """\
graph LR
    valid_first --> valid_second
    invalid-node --> another_node
    another_node --> valid_third
"""

    assert parse_nodes(text) == [
        "valid_first",
        "valid_second",
        "another_node",
        "valid_third",
    ]


def test_parse_edges_ignores_mermaid_declarations():
    text = """\
graph LR
    first --> second
    direction LR
    classDef service fill:#fff
"""

    assert parse_edges(text) == [("first", "second")]


def test_parse_edges_returns_empty_list_for_empty_text():
    assert parse_edges("") == []


def test_parse_edges_returns_empty_list_for_graph_without_edges():
    assert parse_edges("graph LR") == []
