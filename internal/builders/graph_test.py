from internal.builders.graph import GraphBuilder


def test_init_creates_empty_graph():
    builder = GraphBuilder()

    assert builder.data == {
        "nodes": [],
        "edges": [],
    }


def test_add_node_adds_node():
    builder = GraphBuilder()

    builder.add_node("task-001")

    assert builder.data["nodes"] == ["task-001"]


def test_add_node_does_not_add_duplicate_node():
    builder = GraphBuilder()

    builder.add_node("task-001")
    builder.add_node("task-001")

    assert builder.data["nodes"] == ["task-001"]


def test_add_node_preserves_insertion_order():
    builder = GraphBuilder()

    builder.add_node("task-001")
    builder.add_node("task-002")
    builder.add_node("task-003")

    assert builder.data["nodes"] == [
        "task-001",
        "task-002",
        "task-003",
    ]


def test_add_edge_adds_edge():
    builder = GraphBuilder()

    builder.add_edge("task-001", "task-002")

    assert builder.data["edges"] == [
        ("task-001", "task-002"),
    ]


def test_add_edge_allows_duplicate_edges():
    builder = GraphBuilder()

    builder.add_edge("task-001", "task-002")
    builder.add_edge("task-001", "task-002")

    assert builder.data["edges"] == [
        ("task-001", "task-002"),
        ("task-001", "task-002"),
    ]


def test_add_edge_preserves_insertion_order():
    builder = GraphBuilder()

    builder.add_edge("task-001", "task-002")
    builder.add_edge("task-002", "task-003")
    builder.add_edge("task-003", "task-004")

    assert builder.data["edges"] == [
        ("task-001", "task-002"),
        ("task-002", "task-003"),
        ("task-003", "task-004"),
    ]


def test_build_returns_graph_data():
    builder = GraphBuilder()
    builder.add_node("task-001")
    builder.add_node("task-002")
    builder.add_edge("task-001", "task-002")

    result = builder.build()

    assert result == {
        "nodes": ["task-001", "task-002"],
        "edges": [("task-001", "task-002")],
    }


def test_build_returns_deep_copy_of_graph_data():
    builder = GraphBuilder()
    builder.add_node("task-001")
    builder.add_edge("task-001", "task-002")

    result = builder.build()

    assert result is not builder.data
    assert result["nodes"] is not builder.data["nodes"]
    assert result["edges"] is not builder.data["edges"]


def test_build_resets_graph_data():
    builder = GraphBuilder()
    builder.add_node("task-001")
    builder.add_node("task-002")
    builder.add_edge("task-001", "task-002")

    builder.build()

    assert builder.data == {
        "nodes": [],
        "edges": [],
    }


def test_build_preserves_returned_data_after_reset():
    builder = GraphBuilder()
    builder.add_node("task-001")
    builder.add_edge("task-001", "task-002")

    result = builder.build()

    builder.add_node("task-003")
    builder.add_edge("task-003", "task-004")

    assert result == {
        "nodes": ["task-001"],
        "edges": [("task-001", "task-002")],
    }
