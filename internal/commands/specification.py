from __future__ import annotations

from copy import deepcopy
from typing import Protocol
from uuid import uuid4


class SpecificationRepository(Protocol):
    async def list(self) -> list[dict]: ...

    async def get(self, specification_id: str) -> dict | None: ...

    async def save(
        self,
        specification_id: str,
        specification: dict,
    ) -> None: ...

    async def delete(self, specification_id: str) -> None: ...


class Composer(Protocol):
    def compose(self, specification: dict) -> str: ...


class Agent(Protocol):
    async def run(self, context: dict) -> dict | None: ...


class SpecificationListCommand:
    def __init__(self, repository: SpecificationRepository) -> None:
        self._repository = repository

    async def execute(self, data: dict) -> dict:
        specifications = await self._repository.list()

        return {"specifications": specifications}


class SpecificationGetCommand:
    def __init__(self, repository: SpecificationRepository) -> None:
        self._repository = repository

    async def execute(self, data: dict) -> dict | None:
        specification = await self._repository.get(
            data["specification_id"],
        )

        if specification is None:
            return None

        return {"specification": specification}


class SpecificationDeleteCommand:
    def __init__(self, repository: SpecificationRepository) -> None:
        self._repository = repository

    async def execute(self, data: dict) -> dict:
        specification_id = data["specification_id"]

        await self._repository.delete(specification_id)

        return {
            "deleted": True,
            "specification_id": specification_id,
        }


class SpecificationGetStateCommand:
    def __init__(self, repository: SpecificationRepository) -> None:
        self._repository = repository

    async def execute(self, data: dict) -> dict | None:
        specification = await self._repository.get(
            data["specification_id"],
        )

        if specification is None:
            return None

        return {"specification": specification}


class SpecificationSelectNodeCommand:
    def __init__(self, repository: SpecificationRepository) -> None:
        self._repository = repository

    async def execute(self, data: dict) -> dict | None:
        specification = await self._repository.get(
            data["specification_id"],
        )

        if specification is None:
            return None

        node_id = data["node_id"]
        nodes = [specification]

        while nodes:
            component = nodes.pop()

            if component["id"] == node_id:
                return {
                    "selected": True,
                    "node_id": node_id,
                }

            nodes.extend(component.get("children", []))

        return None


class SpecificationGetNodeCommand:
    def __init__(self, repository: SpecificationRepository) -> None:
        self._repository = repository

    async def execute(self, data: dict) -> dict | None:
        specification = await self._repository.get(
            data["specification_id"],
        )

        if specification is None:
            return None

        node_id = data["node_id"]
        nodes = [specification]

        while nodes:
            component = nodes.pop()

            if component["id"] == node_id:
                return {"node": component}

            nodes.extend(component.get("children", []))

        return None


class SpecificationAddNodeCommand:
    def __init__(self, repository: SpecificationRepository) -> None:
        self._repository = repository

    async def execute(self, data: dict) -> dict | None:
        specification_id = data["specification_id"]
        specification = await self._repository.get(specification_id)

        if specification is None:
            return None

        parent_id = data["parent_id"]
        nodes = [specification]
        parent = None

        while nodes:
            component = nodes.pop()

            if component["id"] == parent_id:
                parent = component
                break

            nodes.extend(component.get("children", []))

        if parent is None or "children" not in parent:
            return None

        component_type = data["component_type"]

        component = {
            "id": str(uuid4()),
            "type": component_type,
            "name": data["name"],
        }

        if component_type in {
            "TaskSpecification",
            "SpecificationContainer",
            "Goal",
            "Participants",
            "Diagrams",
            "Gherkins",
            "GoalItem",
            "Version",
            "Participant",
            "Diagram",
            "Scenario",
        }:
            component["children"] = []
        else:
            component["value"] = ""
            component["approved"] = False
            component["messages"] = []

        parent["children"].append(component)

        await self._repository.save(
            specification_id,
            specification,
        )

        return {"component": component}


class SpecificationDeleteNodeCommand:
    def __init__(self, repository: SpecificationRepository) -> None:
        self._repository = repository

    async def execute(self, data: dict) -> dict | None:
        specification_id = data["specification_id"]
        specification = await self._repository.get(specification_id)

        if specification is None:
            return None

        node_id = data["node_id"]

        if specification["id"] == node_id:
            return None

        nodes = [specification]
        parent = None

        while nodes:
            component = nodes.pop()

            for child in component.get("children", []):
                if child["id"] == node_id:
                    parent = component
                    break

                nodes.append(child)

            if parent is not None:
                break

        if parent is None:
            return None

        parent["children"] = [child for child in parent["children"] if child["id"] != node_id]

        await self._repository.save(
            specification_id,
            specification,
        )

        return {
            "deleted": True,
            "node_id": node_id,
        }


class SpecificationUpdateLeafCommand:
    def __init__(self, repository: SpecificationRepository) -> None:
        self._repository = repository

    async def execute(self, data: dict) -> dict | None:
        specification_id = data["specification_id"]
        specification = await self._repository.get(specification_id)

        if specification is None:
            return None

        node_id = data["node_id"]
        nodes = [specification]
        component = None

        while nodes:
            current = nodes.pop()

            if current["id"] == node_id:
                component = current
                break

            nodes.extend(current.get("children", []))

        if component is None or "children" in component:
            return None

        component["value"] = data["value"]
        component["approved"] = False

        await self._repository.save(
            specification_id,
            specification,
        )

        return {"component": component}


class SpecificationApproveLeafCommand:
    def __init__(self, repository: SpecificationRepository) -> None:
        self._repository = repository

    async def execute(self, data: dict) -> dict | None:
        specification_id = data["specification_id"]
        specification = await self._repository.get(specification_id)

        if specification is None:
            return None

        node_id = data["node_id"]
        nodes = [specification]
        component = None

        while nodes:
            current = nodes.pop()

            if current["id"] == node_id:
                component = current
                break

            nodes.extend(current.get("children", []))

        if component is None or "children" in component:
            return None

        component["approved"] = True

        await self._repository.save(
            specification_id,
            specification,
        )

        return {"component": component}


class SpecificationSendMessageCommand:
    def __init__(
        self,
        repository: SpecificationRepository,
        agent: Agent,
    ) -> None:
        self._repository = repository
        self._agent = agent

    async def execute(self, data: dict) -> dict | None:
        specification_id = data["specification_id"]
        specification = await self._repository.get(specification_id)

        if specification is None:
            return None

        node_id = data["node_id"]
        nodes = [specification]
        component = None

        while nodes:
            current = nodes.pop()

            if current["id"] == node_id:
                component = current
                break

            nodes.extend(current.get("children", []))

        if component is None or "children" in component:
            return None

        approved_components = []
        nodes = [specification]

        while nodes:
            current = nodes.pop()

            if "children" not in current and current.get("approved", False):
                approved_components.append(deepcopy(current))

            nodes.extend(current.get("children", []))

        message = data["message"]

        component.setdefault("messages", []).append(
            {
                "role": "user",
                "content": message,
            },
        )

        await self._repository.save(
            specification_id,
            specification,
        )

        result = await self._agent.run(
            {
                "specification": specification,
                "component": component,
                "approved_components": approved_components,
                "message": message,
            },
        )

        if result is None:
            return None

        component["value"] = result["value"]
        component["approved"] = False
        component["messages"].append(
            {
                "role": "assistant",
                "content": result["message"],
            },
        )

        await self._repository.save(
            specification_id,
            specification,
        )

        return {"component": component}


class SpecificationPreviewCommand:
    def __init__(
        self,
        repository: SpecificationRepository,
        composer: Composer,
    ) -> None:
        self._repository = repository
        self._composer = composer

    async def execute(self, data: dict) -> dict | None:
        specification = await self._repository.get(
            data["specification_id"],
        )

        if specification is None:
            return None

        return {
            "markdown": self._composer.compose(specification),
        }


class SpecificationSaveCommand:
    def __init__(self, repository: SpecificationRepository) -> None:
        self._repository = repository

    async def execute(self, data: dict) -> dict | None:
        specification_id = data["specification_id"]
        specification = await self._repository.get(specification_id)

        if specification is None:
            return None

        await self._repository.save(
            specification_id,
            specification,
        )

        return {
            "saved": True,
            "specification_id": specification_id,
        }
