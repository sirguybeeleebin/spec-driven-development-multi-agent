from typing import TypedDict


class GraphNode(TypedDict):
    id: str


class GraphEdge(TypedDict):
    source: str
    target: str


class Graph(TypedDict):
    nodes: list[GraphNode]
    edges: list[GraphEdge]
