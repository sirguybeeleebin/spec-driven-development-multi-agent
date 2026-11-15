from __future__ import annotations

import re


class GraphParser:
    def parse(self, text: str) -> dict:
        pattern = re.compile(
            r"^\s*([A-Za-z0-9_]+)\s*-->\s*([A-Za-z0-9_]+)\s*$",
            re.MULTILINE,
        )

        edges = pattern.findall(text)
        nodes = list(dict.fromkeys(node for source, target in edges for node in (source, target)))

        return {
            "nodes": nodes,
            "edges": edges,
        }
