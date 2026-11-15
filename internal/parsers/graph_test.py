from internal.parsers.graph import EdgesParser, NodesParser


def test_nodes_parser_returns_all_unique_nodes():
    text = """flowchart TD
    A --> B
    B --> C
    C --> A
"""

    assert NodesParser().parse(text) == ["A", "B", "C"]


def test_nodes_parser_preserves_order():
    text = """A --> C
    B --> A
    C --> D
"""

    assert NodesParser().parse(text) == ["A", "C", "B", "D"]


def test_nodes_parser_returns_empty_without_edges():
    text = """flowchart TD
    A
    B
"""

    assert NodesParser().parse(text) == []


def test_nodes_parser_ignores_invalid_edges():
    text = """A --> B
    A -->
    --> C
    A --- C
    A --> B --> C
"""

    assert NodesParser().parse(text) == ["A", "B"]


def test_nodes_parser_accepts_underscores_and_digits():
    text = """node_1 --> node_2
    _node3 --> node_1
"""

    assert NodesParser().parse(text) == [
        "node_1",
        "node_2",
        "_node3",
    ]


def test_nodes_parser_accepts_surrounding_whitespace():
    text = """    A    -->    B
\tB\t-->\tC
"""

    assert NodesParser().parse(text) == ["A", "B", "C"]


def test_edges_parser_returns_all_edges():
    text = """flowchart TD
    A --> B
    B --> C
    C --> A
"""

    assert EdgesParser().parse(text) == [
        ("A", "B"),
        ("B", "C"),
        ("C", "A"),
    ]


def test_edges_parser_preserves_duplicate_edges():
    text = """A --> B
    B --> A
    A --> B
"""

    assert EdgesParser().parse(text) == [
        ("A", "B"),
        ("B", "A"),
        ("A", "B"),
    ]


def test_edges_parser_returns_empty_without_edges():
    text = """flowchart TD
    A
    B
"""

    assert EdgesParser().parse(text) == []


def test_edges_parser_ignores_invalid_edges():
    text = """A --> B
    A -->
    --> C
    A --- C
    A --> B --> C
"""

    assert EdgesParser().parse(text) == [
        ("A", "B"),
    ]


def test_edges_parser_accepts_underscores_and_digits():
    text = """node_1 --> node_2
    _node3 --> node_1
"""

    assert EdgesParser().parse(text) == [
        ("node_1", "node_2"),
        ("_node3", "node_1"),
    ]


def test_edges_parser_accepts_surrounding_whitespace():
    text = """    A    -->    B
\tB\t-->\tC
"""

    assert EdgesParser().parse(text) == [
        ("A", "B"),
        ("B", "C"),
    ]
