from copy import deepcopy
from typing import Any


class Configurator:
    def __init__(
        self,
        config: dict[str, Any],
    ) -> None:
        self.config = deepcopy(config)

    def get_definition(
        self,
        definition_path: str,
    ) -> dict[str, Any]:
        definition = self._get_definition(definition_path)

        return deepcopy(definition)

    def get_children(
        self,
        definition_path: str,
    ) -> dict[str, dict[str, Any]]:
        definition = self._get_definition(definition_path)

        children: dict[str, dict[str, Any]] = {}

        for child in definition.get("children", []):
            if len(child) != 1:
                raise ValueError(
                    f"Child definition must contain exactly one entry: {definition_path}",
                )

            component_id, component_definition = next(iter(child.items()))

            children[component_id] = deepcopy(component_definition)

        return children

    def _get_definition(
        self,
        definition_path: str,
    ) -> dict[str, Any]:
        definition = self.config

        if not definition_path:
            return definition

        for component_id in definition_path.split("."):
            for child in definition.get("children", []):
                if len(child) != 1:
                    raise ValueError(
                        f"Child definition must contain exactly one entry: {component_id}",
                    )

                child_id, child_definition = next(iter(child.items()))

                if child_id == component_id:
                    definition = child_definition
                    break
            else:
                raise KeyError(
                    f"Definition not found: {definition_path}",
                )

        return definition
