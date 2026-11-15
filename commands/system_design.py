from __future__ import annotations

from copy import deepcopy
from typing import Protocol

from models import ComponentTypes


class SpecificationRepository(Protocol):
    async def get(
        self,
        specification_id: str,
    ) -> dict | None: ...

    async def save(
        self,
        specification_id: str,
        specification: dict,
    ) -> None: ...


class Composer(Protocol):
    def compose(
        self,
        specification: dict,
    ) -> str: ...


class Agent(Protocol):
    async def run(
        self,
        context: dict,
    ) -> dict: ...


class SystemDesignGetStateCommand:
    def __init__(
        self,
        repository: SpecificationRepository,
    ) -> None:
        self.repository = repository

    async def execute(self, data: dict) -> dict:
        specification = await self.repository.get(
            data["specification_id"],
        )

        if specification is None:
            return {}

        return {"specification": specification}


class SystemDesignGetComponentCommand:
    def __init__(
        self,
        repository: SpecificationRepository,
    ) -> None:
        self.repository = repository

    async def execute(self, data: dict) -> dict:
        specification = await self.repository.get(
            data["specification_id"],
        )

        if specification is None:
            return {}

        pending = list(reversed(specification["children"]))

        while pending:
            component = pending.pop()

            if component["id"] == data["component_id"]:
                return {"component": component}

            if component["type"] == ComponentTypes.COMPONENT:
                pending.extend(reversed(component["children"]))

        return {}


class SystemDesignGetParentComponentCommand:
    def __init__(
        self,
        repository: SpecificationRepository,
    ) -> None:
        self.repository = repository

    async def execute(self, data: dict) -> dict:
        specification = await self.repository.get(
            data["specification_id"],
        )

        if specification is None:
            return {}

        pending = [(specification, child) for child in reversed(specification["children"])]

        while pending:
            parent, component = pending.pop()

            if component["id"] == data["component_id"]:
                return {
                    "parent_component_id": parent["id"],
                }

            if component["type"] == ComponentTypes.COMPONENT:
                pending.extend((component, child) for child in reversed(component["children"]))

        return {}


class SystemDesignAddComponentCommand:
    def __init__(
        self,
        repository: SpecificationRepository,
    ) -> None:
        self.repository = repository

    async def execute(self, data: dict) -> dict:
        specification_id = data["specification_id"]
        parent_component_id = data["parent_component_id"]
        component_id = data["component_id"]
        component_type = data["component_type"]
        name = data["name"]
        definition = data["definition"]

        specification = await self.repository.get(specification_id)

        if specification is None:
            return {}

        if definition["type"] != component_type:
            return {}

        if specification["id"] == parent_component_id:
            parent = specification
            definition_path = [component_id]

        else:
            pending = list(reversed(specification["children"]))
            parent = None

            while pending:
                current = pending.pop()

                if current["id"] == parent_component_id:
                    parent = current
                    break

                if current["type"] == ComponentTypes.COMPONENT:
                    pending.extend(reversed(current["children"]))

            if parent is None or parent["type"] != ComponentTypes.COMPONENT:
                return {}

            if component_id not in definition["parent_children"]:
                return {}

            definition_path = [
                *parent["definition_path"],
                component_id,
            ]

        component = {
            "id": component_id,
            "type": component_type,
            "name": name,
            "definition_path": definition_path,
            "approved": False,
            "children": [],
        }

        if component_type == ComponentTypes.FIELD:
            component["value"] = deepcopy(definition["default"])
            component["messages"] = []

        parent["children"].append(component)

        await self.repository.save(
            specification_id,
            specification,
        )

        return {"component": component}


class SystemDesignDeleteComponentCommand:
    def __init__(
        self,
        repository: SpecificationRepository,
    ) -> None:
        self.repository = repository

    async def execute(self, data: dict) -> dict:
        specification_id = data["specification_id"]
        component_id = data["component_id"]

        specification = await self.repository.get(specification_id)

        if specification is None:
            return {}

        pending = [(specification, child) for child in reversed(specification["children"])]

        while pending:
            parent, component = pending.pop()

            if component["id"] == component_id:
                parent["children"].remove(component)

                await self.repository.save(
                    specification_id,
                    specification,
                )

                return {
                    "deleted": True,
                    "component_id": component_id,
                }

            if component["type"] == ComponentTypes.COMPONENT:
                pending.extend((component, child) for child in reversed(component["children"]))

        return {}


class SystemDesignUpdateComponentCommand:
    def __init__(
        self,
        repository: SpecificationRepository,
    ) -> None:
        self.repository = repository

    async def execute(self, data: dict) -> dict:
        specification_id = data["specification_id"]
        component_id = data["component_id"]
        value = data["value"]

        specification = await self.repository.get(specification_id)

        if specification is None:
            return {}

        pending = list(reversed(specification["children"]))

        while pending:
            component = pending.pop()

            if component["id"] == component_id:
                if component["type"] != ComponentTypes.FIELD:
                    return {}

                component["value"] = deepcopy(value)
                component["approved"] = False

                await self.repository.save(
                    specification_id,
                    specification,
                )

                return {"component": component}

            if component["type"] == ComponentTypes.COMPONENT:
                pending.extend(reversed(component["children"]))

        return {}


class SystemDesignApproveComponentCommand:
    def __init__(
        self,
        repository: SpecificationRepository,
    ) -> None:
        self.repository = repository

    async def execute(self, data: dict) -> dict:
        specification_id = data["specification_id"]
        component_id = data["component_id"]

        specification = await self.repository.get(specification_id)

        if specification is None:
            return {}

        pending = list(reversed(specification["children"]))

        while pending:
            component = pending.pop()

            if component["id"] == component_id:
                component["approved"] = True

                await self.repository.save(
                    specification_id,
                    specification,
                )

                return {"component": component}

            if component["type"] == ComponentTypes.COMPONENT:
                pending.extend(reversed(component["children"]))

        return {}


class SystemDesignSendMessageCommand:
    def __init__(
        self,
        repository: SpecificationRepository,
        agent: Agent,
    ) -> None:
        self.repository = repository
        self.agent = agent

    async def execute(self, data: dict) -> dict:
        specification_id = data["specification_id"]
        component_id = data["component_id"]
        message = data["message"]

        specification = await self.repository.get(specification_id)

        if specification is None:
            return {}

        pending = list(reversed(specification["children"]))
        component = None

        while pending:
            current = pending.pop()

            if current["id"] == component_id:
                component = current
                break

            if current["type"] == ComponentTypes.COMPONENT:
                pending.extend(reversed(current["children"]))

        if component is None:
            return {}

        if component["type"] != ComponentTypes.FIELD or not component["approved"]:
            return {}

        approved_specification = deepcopy(specification)

        pending = [
            (
                specification["children"],
                approved_specification["children"],
            ),
        ]

        while pending:
            original_children, copied_children = pending.pop()
            approved_children = []

            for original, copied in zip(
                original_children,
                copied_children,
                strict=True,
            ):
                if not original["approved"]:
                    continue

                approved_children.append(copied)

                if original["type"] == ComponentTypes.COMPONENT:
                    pending.append(
                        (
                            original["children"],
                            copied["children"],
                        ),
                    )

            copied_children[:] = approved_children

        component["messages"].append(
            {
                "role": "user",
                "content": message,
            },
        )

        await self.repository.save(
            specification_id,
            specification,
        )

        result = await self.agent.run(
            {
                "specification": approved_specification,
                "component_id": component_id,
                "message": message,
            },
        )

        if "final" not in result:
            return {}

        final = result["final"]

        if "value" not in final or "message" not in final:
            return {}

        component["value"] = deepcopy(final["value"])
        component["approved"] = False
        component["messages"].append(
            {
                "role": "assistant",
                "content": final["message"],
            },
        )

        await self.repository.save(
            specification_id,
            specification,
        )

        return {"component": component}


class SystemDesignPreviewCommand:
    def __init__(
        self,
        repository: SpecificationRepository,
        composer: Composer,
    ) -> None:
        self.repository = repository
        self.composer = composer

    async def execute(self, data: dict) -> dict:
        specification = await self.repository.get(
            data["specification_id"],
        )

        if specification is None:
            return {}

        return {
            "markdown": self.composer.compose(specification),
        }


class SystemDesignSaveCommand:
    def __init__(
        self,
        repository: SpecificationRepository,
    ) -> None:
        self.repository = repository

    async def execute(self, data: dict) -> dict:
        specification_id = data["specification_id"]

        specification = await self.repository.get(specification_id)

        if specification is None:
            return {}

        await self.repository.save(
            specification_id,
            specification,
        )

        return {"saved": True}
