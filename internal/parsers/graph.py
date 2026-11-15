from __future__ import annotations

import re

_EDGE_PATTERN = re.compile(
    r"^\s*([A-Za-z0-9_]+)\s*-->\s*([A-Za-z0-9_]+)\s*$",
    re.MULTILINE,
)


def parse_nodes(text: str) -> list[str]:
    return list(dict.fromkeys(node for source, target in _EDGE_PATTERN.findall(text) for node in (source, target)))


def parse_edges(text: str) -> list[tuple[str, str]]:
    return _EDGE_PATTERN.findall(text)
