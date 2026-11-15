from __future__ import annotations


class Composer:
    def compose(self, specification: dict) -> str:
        markdown = f"# {specification['name']}\n"

        nodes = [(component, 2, False) for component in reversed(specification["children"])]

        while nodes:
            component, level, closing = nodes.pop()

            if component["type"] == "component":
                if not component["approved"]:
                    continue

                if closing:
                    markdown += "\n"
                    continue

                markdown += f"\n{'#' * level} {component['name']}\n"

                nodes.append((component, level, True))

                nodes.extend((child, level + 1, False) for child in reversed(component["children"]))

                continue

            if component["type"] != "field":
                continue

            if not component["approved"]:
                continue

            content = component["value"]["content"]

            if content:
                markdown += f"\n{content}\n"

        return markdown
