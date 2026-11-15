from __future__ import annotations

from copy import deepcopy
from typing import Protocol

from internal.models import ExecutionStatuses, TestResultStatuses


class TaskRepository(Protocol):
    async def list(self) -> list[dict]: ...

    async def get(self, task_id: str) -> dict: ...

    async def save(self, task_id: str, data: dict) -> None: ...


class Agent(Protocol):
    async def run(self, context: dict) -> dict: ...


class TaskCancelCommand:
    def __init__(self, repository: TaskRepository) -> None:
        self.repository = repository

    async def execute(self, args: dict) -> dict:
        task_id = args["task_id"]
        task = await self.repository.get(task_id)

        task["status"] = ExecutionStatuses.CANCELLED
        await self.repository.save(task_id, task)

        return {
            "task_id": task_id,
            "status": task["status"],
        }


class TaskListCommand:
    def __init__(self, repository: TaskRepository) -> None:
        self.repository = repository

    async def execute(self, args: dict) -> dict:
        return {
            "tasks": await self.repository.list(),
        }


class TaskRunCommand:
    def __init__(
        self,
        researcher_agent: Agent,
        implementer_agent: Agent,
        tester_agent: Agent,
        fixer_agent: Agent,
    ) -> None:
        self.researcher_agent = researcher_agent
        self.implementer_agent = implementer_agent
        self.tester_agent = tester_agent
        self.fixer_agent = fixer_agent

    async def execute(self, args: dict) -> dict:
        context = deepcopy(args)
        task = context["task"]

        context["researcher_agent_results"] = await self.researcher_agent.run(context)

        context["implementer_agent_results"] = {}

        for participant in task["participants"]:
            context["current_participant"] = participant

            result = await self.implementer_agent.run(context)

            context["implementer_agent_results"][participant["fqn"]] = result

        context["tester_agent_results"] = []

        for gherkin in task["gherkins"]:
            context["current_gherkin"] = gherkin

            result = await self.tester_agent.run(context)

            context["tester_agent_results"].append(result)

            final = result.get("final", {})

            if final.get("status") != TestResultStatuses.FAILED:
                continue

            context["fixer_agent_results"] = context.get(
                "fixer_agent_results",
                [],
            )

            for fqn in gherkin["fqns"]:
                context["current_fqn"] = fqn
                context["implementation_files"] = (
                    context["implementer_agent_results"][fqn].get("final", {}).get("files", [])
                )
                context["test_files"] = final.get("files", [])

                fixer_result = await self.fixer_agent.run(context)

                context["fixer_agent_results"].append(fixer_result)

        return context
