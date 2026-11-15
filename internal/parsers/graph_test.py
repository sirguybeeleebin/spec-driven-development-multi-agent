from __future__ import annotations

import pytest

from internal.parsers.graph import GraphParser


@pytest.fixture
def parser() -> GraphParser:
    return GraphParser()


def test_parse_returns_empty_graph_for_empty_text(parser: GraphParser) -> None:
    assert parser.parse("") == {
        "nodes": [],
        "edges": [],
    }


def test_parse_returns_empty_graph_when_no_edges_exist(
    parser: GraphParser,
) -> None:
    text = """
    This is not a graph.
    A -> B
    A -- B
    """

    assert parser.parse(text) == {
        "nodes": [],
        "edges": [],
    }


def test_parse_parses_single_edge(parser: GraphParser) -> None:
    assert parser.parse("A --> B") == {
        "nodes": ["A", "B"],
        "edges": [("A", "B")],
    }


def test_parse_parses_multiple_edges(parser: GraphParser) -> None:
    text = """
    A --> B
    B --> C
    C --> D
    """

    assert parser.parse(text) == {
        "nodes": ["A", "B", "C", "D"],
        "edges": [
            ("A", "B"),
            ("B", "C"),
            ("C", "D"),
        ],
    }


def test_parse_preserves_edge_order(parser: GraphParser) -> None:
    text = """
    C --> A
    B --> D
    A --> B
    """

    assert parser.parse(text) == {
        "nodes": ["C", "A", "B", "D"],
        "edges": [
            ("C", "A"),
            ("B", "D"),
            ("A", "B"),
        ],
    }


def test_parse_removes_duplicate_nodes(parser: GraphParser) -> None:
    text = """
    A --> B
    B --> A
    A --> C
    """

    assert parser.parse(text) == {
        "nodes": ["A", "B", "C"],
        "edges": [
            ("A", "B"),
            ("B", "A"),
            ("A", "C"),
        ],
    }


def test_parse_preserves_duplicate_edges(parser: GraphParser) -> None:
    text = """
    A --> B
    A --> B
    """

    assert parser.parse(text) == {
        "nodes": ["A", "B"],
        "edges": [
            ("A", "B"),
            ("A", "B"),
        ],
    }


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("node_1 --> node_2", [("node_1", "node_2")]),
        ("Node123 --> NODE456", [("Node123", "NODE456")]),
        ("A1_B2 --> C3_D4", [("A1_B2", "C3_D4")]),
    ],
)
def test_parse_supports_alphanumeric_and_underscore_names(
    parser: GraphParser,
    text: str,
    expected: list[tuple[str, str]],
) -> None:
    assert parser.parse(text)["edges"] == expected


def test_parse_ignores_whitespace_around_edge(parser: GraphParser) -> None:
    text = "  A   -->   B  "

    assert parser.parse(text) == {
        "nodes": ["A", "B"],
        "edges": [("A", "B")],
    }


def test_parse_parses_edges_on_separate_lines(parser: GraphParser) -> None:
    text = "A --> B\nB --> C"

    assert parser.parse(text) == {
        "nodes": ["A", "B", "C"],
        "edges": [
            ("A", "B"),
            ("B", "C"),
        ],
    }


def test_parse_ignores_invalid_lines_between_edges(
    parser: GraphParser,
) -> None:
    text = """
    A --> B
    invalid line
    B -> C
    C --> D
    """

    assert parser.parse(text) == {
        "nodes": ["A", "B", "C", "D"],
        "edges": [
            ("A", "B"),
            ("C", "D"),
        ],
    }


def test_parse_does_not_match_names_with_hyphens(
    parser: GraphParser,
) -> None:
    text = """
    node-a --> node-b
    A --> B
    """

    assert parser.parse(text) == {
        "nodes": ["A", "B"],
        "edges": [("A", "B")],
    }


def test_parse_does_not_match_names_with_spaces(
    parser: GraphParser,
) -> None:
    text = """
    Node A --> Node B
    A --> B
    """

    assert parser.parse(text) == {
        "nodes": ["A", "B"],
        "edges": [("A", "B")],
    }


def test_parse_ignores_edges_with_extra_content_on_line(
    parser: GraphParser,
) -> None:
    text = """
    A --> B extra
    extra A --> B
    A --> B
    """

    assert parser.parse(text) == {
        "nodes": ["A", "B"],
        "edges": [("A", "B")],
    }
