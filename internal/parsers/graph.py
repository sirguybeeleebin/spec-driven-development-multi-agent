import re


class NodesParser:
    def parse(self, text: str) -> list[str]:
        return list(
            dict.fromkeys(
                node
                for source, target in re.findall(
                    r"^\s*([A-Za-z_]\w*)\s*-->\s*([A-Za-z_]\w*)\s*$",
                    text,
                    re.MULTILINE,
                )
                for node in (source, target)
            )
        )


class EdgesParser:
    def parse(self, text: str) -> list[tuple[str, str]]:
        return [
            (source, target)
            for source, target in re.findall(
                r"^\s*([A-Za-z_]\w*)\s*-->\s*([A-Za-z_]\w*)\s*$",
                text,
                re.MULTILINE,
            )
        ]
