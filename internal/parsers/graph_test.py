from __future__ import annotations

import pytest

from internal.parsers.graph import parse_edges, parse_nodes


def test_parse_nodes_returns_nodes_from_edges() -> None:
    text = """\
A --> B
B --> C
"""
    assert parse_nodes(text) == ["A", "B", "C"]


def test_parse_nodes_preserves_first_occurrence_order() -> None:
    text = """\
B --> A
A --> C
B --> C
"""
    assert parse_nodes(text) == ["B", "A", "C"]


def test_parse_nodes_removes_duplicates() -> None:
    text = """\
A --> B
A --> B
B --> A
"""
    assert parse_nodes(text) == ["A", "B"]


def test_parse_nodes_supports_underscores_and_digits() -> None:
    text = """\
Node_1 --> Node_2
Node_2 --> Node_3
"""
    assert parse_nodes(text) == ["Node_1", "Node_2", "Node_3"]


def test_parse_nodes_ignores_invalid_edges() -> None:
    text = "\n".join(
        [
            "A --> B",
            "A -> C",
            "A -->",
            "--> D",
            "Node A --> B",
            "A --> Node B",
        ]
    )
    assert parse_nodes(text) == ["A", "B"]


def test_parse_nodes_ignores_text_without_edges() -> None:
    assert parse_nodes("No graph edges here") == []


def test_parse_nodes_returns_empty_for_empty_text() -> None:
    assert parse_nodes("") == []


def test_parse_nodes_strips_surrounding_whitespace() -> None:
    text = "\n".join(
        [
            "    A --> B    ",
            "",
            "    B --> C    ",
        ]
    )
    assert parse_nodes(text) == ["A", "B", "C"]


def test_parse_edges_returns_edges() -> None:
    text = """\
A --> B
B --> C
"""
    assert parse_edges(text) == [
        ("A", "B"),
        ("B", "C"),
    ]


def test_parse_edges_preserves_order() -> None:
    text = """\
C --> A
A --> B
B --> C
"""
    assert parse_edges(text) == [
        ("C", "A"),
        ("A", "B"),
        ("B", "C"),
    ]


def test_parse_edges_preserves_duplicate_edges() -> None:
    text = """\
A --> B
A --> B
B --> A
"""
    assert parse_edges(text) == [
        ("A", "B"),
        ("A", "B"),
        ("B", "A"),
    ]


def test_parse_edges_supports_underscores_and_digits() -> None:
    text = """\
Node_1 --> Node_2
Node_2 --> Node_3
"""
    assert parse_edges(text) == [
        ("Node_1", "Node_2"),
        ("Node_2", "Node_3"),
    ]


def test_parse_edges_ignores_invalid_edges() -> None:
    text = "\n".join(
        [
            "A --> B",
            "A -> C",
            "A -->",
            "--> D",
            "Node A --> B",
            "A --> Node B",
        ]
    )
    assert parse_edges(text) == [("A", "B")]


def test_parse_edges_ignores_text_without_edges() -> None:
    assert parse_edges("No graph edges here") == []


def test_parse_edges_returns_empty_for_empty_text() -> None:
    assert parse_edges("") == []


def test_parse_edges_strips_surrounding_whitespace() -> None:
    text = "\n".join(
        [
            "    A --> B    ",
            "",
            "    B --> C    ",
        ]
    )
    assert parse_edges(text) == [
        ("A", "B"),
        ("B", "C"),
    ]


@pytest.mark.parametrize(
    "text",
    [
        "A --> B extra",
        "A --> B --> C",
        "A -> B",
        "A --- B",
        "A ==> B",
        "A --> B C",
    ],
)
def test_parse_edges_rejects_malformed_lines(text: str) -> None:
    assert parse_edges(text) == []
