from copy import deepcopy

from internal.models import Graph


class GraphBuilder:
    def __init__(self) -> None:
        self.data = {
            "nodes": [],
            "edges": [],
        }

    def add_node(self, node: str) -> None:
        if node not in self.data["nodes"]:
            self.data["nodes"].append(node)

    def add_edge(self, source: str, target: str) -> None:
        self.data["edges"].append((source, target))

    def build(self) -> Graph:
        data = deepcopy(self.data)

        self.data = {
            "nodes": [],
            "edges": [],
        }

        return data
