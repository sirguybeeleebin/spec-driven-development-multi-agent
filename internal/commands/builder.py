from __future__ import annotations

from typing import Protocol


class TaskRepository(Protocol):
    async def get(self, task_id: str) -> dict: ...

    async def save(self, task_id: str, data: dict) -> None: ...


class Agent(Protocol):
    async def run(self, context: dict) -> dict: ...


class BuilderAddItemCommand:
    def __init__(self, repository: TaskRepository) -> None:
        self.repository = repository

    async def execute(self, args: dict) -> dict:
        task_id = args["task_id"]
        section = args["section"]
        item = args["item"]

        state = await self.repository.get(task_id)
        sections = state["sections"]

        sections[section]["items"].append(item)
        await self.repository.save(task_id, state)

        return {
            "task_id": task_id,
            "section": section,
            "item": item,
        }


class BuilderApproveItemCommand:
    def __init__(self, repository: TaskRepository) -> None:
        self.repository = repository

    async def execute(self, args: dict) -> dict:
        task_id = args["task_id"]
        section = args["section"]
        item_id = args["item_id"]

        state = await self.repository.get(task_id)

        item = next(item for item in state["sections"][section]["items"] if item["id"] == item_id)

        version = next(version for version in item["versions"] if version["version"] == item["current_version"])

        version["approved"] = True
        await self.repository.save(task_id, state)

        return {
            "task_id": task_id,
            "section": section,
            "item_id": item_id,
            "version": item["current_version"],
            "approved": True,
        }


class BuilderApproveSectionCommand:
    def __init__(self, repository: TaskRepository) -> None:
        self.repository = repository

    async def execute(self, args: dict) -> dict:
        task_id = args["task_id"]
        section = args["section"]

        state = await self.repository.get(task_id)

        for item in state["sections"][section]["items"]:
            version = next(version for version in item["versions"] if version["version"] == item["current_version"])
            version["approved"] = True

        await self.repository.save(task_id, state)

        return {
            "task_id": task_id,
            "section": section,
            "approved": True,
        }


class BuilderDeleteItemCommand:
    def __init__(self, repository: TaskRepository) -> None:
        self.repository = repository

    async def execute(self, args: dict) -> dict:
        task_id = args["task_id"]
        section = args["section"]
        item_id = args["item_id"]

        state = await self.repository.get(task_id)

        state["sections"][section]["items"] = [
            item for item in state["sections"][section]["items"] if item["id"] != item_id
        ]

        await self.repository.save(task_id, state)

        return {
            "task_id": task_id,
            "section": section,
            "item_id": item_id,
            "deleted": True,
        }


class BuilderGetStateCommand:
    def __init__(self, repository: TaskRepository) -> None:
        self.repository = repository

    async def execute(self, args: dict) -> dict:
        task_id = args["task_id"]
        state = await self.repository.get(task_id)

        return {
            "task_id": task_id,
            "state": state,
        }


class BuilderMessageCommand:
    def __init__(
        self,
        repository: TaskRepository,
        agent: Agent,
    ) -> None:
        self.repository = repository
        self.agent = agent

    async def execute(self, args: dict) -> dict:
        task_id = args["task_id"]
        state = await self.repository.get(task_id)

        context = {
            "task_id": task_id,
            "state": state,
            "section": args["section"],
            "message": args["message"],
        }

        return await self.agent.run(context)


class BuilderSaveCommand:
    def __init__(self, repository: TaskRepository) -> None:
        self.repository = repository

    async def execute(self, args: dict) -> dict:
        task_id = args["task_id"]
        data = args["data"]

        await self.repository.save(task_id, data)

        return {
            "task_id": task_id,
            "saved": True,
        }


class BuilderSelectItemCommand:
    def __init__(self, repository: TaskRepository) -> None:
        self.repository = repository

    async def execute(self, args: dict) -> dict:
        task_id = args["task_id"]
        section = args["section"]
        item_id = args["item_id"]

        state = await self.repository.get(task_id)

        item = next(item for item in state["sections"][section]["items"] if item["id"] == item_id)

        item["selected"] = True
        await self.repository.save(task_id, state)

        return {
            "task_id": task_id,
            "section": section,
            "item_id": item_id,
            "selected": True,
        }
