from __future__ import annotations

import pytest

from parsers.graph import GraphParser


@pytest.fixture
def parser() -> GraphParser:
    return GraphParser()


def test_parse_single_edge(parser: GraphParser) -> None:
    result = parser.parse("A --> B")

    assert result == {
        "nodes": ["A", "B"],
        "edges": [("A", "B")],
    }


def test_parse_multiple_edges(parser: GraphParser) -> None:
    result = parser.parse(
        """
        A --> B
        B --> C
        C --> D
        """
    )

    assert result == {
        "nodes": ["A", "B", "C", "D"],
        "edges": [
            ("A", "B"),
            ("B", "C"),
            ("C", "D"),
        ],
    }


def test_parse_preserves_node_order(parser: GraphParser) -> None:
    result = parser.parse(
        """
        C --> A
        B --> C
        D --> A
        """
    )

    assert result["nodes"] == ["C", "A", "B", "D"]


def test_parse_preserves_edge_order(parser: GraphParser) -> None:
    result = parser.parse(
        """
        B --> C
        A --> D
        C --> A
        """
    )

    assert result["edges"] == [
        ("B", "C"),
        ("A", "D"),
        ("C", "A"),
    ]


def test_parse_removes_duplicate_nodes(parser: GraphParser) -> None:
    result = parser.parse(
        """
        A --> B
        B --> A
        A --> C
        """
    )

    assert result["nodes"] == ["A", "B", "C"]


def test_parse_keeps_duplicate_edges(parser: GraphParser) -> None:
    result = parser.parse(
        """
        A --> B
        A --> B
        """
    )

    assert result == {
        "nodes": ["A", "B"],
        "edges": [
            ("A", "B"),
            ("A", "B"),
        ],
    }


def test_parse_accepts_underscores_and_digits(
    parser: GraphParser,
) -> None:
    result = parser.parse(
        """
        node_1 --> node_2
        NODE_3 --> node_4
        """
    )

    assert result == {
        "nodes": ["node_1", "node_2", "NODE_3", "node_4"],
        "edges": [
            ("node_1", "node_2"),
            ("NODE_3", "node_4"),
        ],
    }


def test_parse_accepts_whitespace(parser: GraphParser) -> None:
    result = parser.parse(
        """
            A    -->    B
        C-->D
        """
    )

    assert result == {
        "nodes": ["A", "B", "C", "D"],
        "edges": [
            ("A", "B"),
            ("C", "D"),
        ],
    }


def test_parse_ignores_invalid_lines(parser: GraphParser) -> None:
    result = parser.parse(
        """
        A --> B
        A -> C
        A ---> D
        A --> B-C
        A --> B C
        """
    )

    assert result == {
        "nodes": ["A", "B"],
        "edges": [("A", "B")],
    }


@pytest.mark.parametrize(
    "text",
    [
        "",
        " ",
        "\n",
        "A",
        "A -> B",
        "A --- B",
        "A -->",
        "--> B",
    ],
)
def test_parse_returns_empty_graph_without_valid_edges(
    parser: GraphParser,
    text: str,
) -> None:
    assert parser.parse(text) == {
        "nodes": [],
        "edges": [],
    }


def test_parse_ignores_text_around_edges(parser: GraphParser) -> None:
    result = parser.parse(
        """
        graph TD
        A --> B
        B --> C
        graph LR
        """
    )

    assert result == {
        "nodes": ["A", "B", "C"],
        "edges": [
            ("A", "B"),
            ("B", "C"),
        ],
    }
