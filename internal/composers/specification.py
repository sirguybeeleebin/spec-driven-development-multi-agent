from __future__ import annotations


class SpecificationComposer:
    def compose(self, specification: dict) -> str:
        markdown = f"# {specification['name']}\n"

        nodes = [(component, 2) for component in reversed(specification.get("children", []))]

        while nodes:
            component, level = nodes.pop()

            if "children" in component:
                markdown += f"\n{'#' * level} {component['name']}\n"

                nodes.extend((child, level + 1) for child in reversed(component["children"]))

                continue

            if not component.get("approved", False):
                continue

            markdown += f"\n{component.get('value', '')}\n"

        return markdown
