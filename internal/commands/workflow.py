from __future__ import annotations

from copy import deepcopy
from typing import Protocol

from internal.models import ExecutionStatuses, TaskStatuses, TestResultStatuses


class WorkflowRepository(Protocol):
    async def list(self) -> list[dict]: ...

    async def get(self, workflow_id: str) -> dict: ...

    async def save(self, workflow_id: str, data: dict) -> None: ...


class Agent(Protocol):
    async def run(self, context: dict) -> dict: ...


class WorkflowCancelCommand:
    def __init__(self, repository: WorkflowRepository) -> None:
        self.repository = repository

    async def execute(self, args: dict) -> dict:
        workflow_id = args["workflow_id"]
        workflow = await self.repository.get(workflow_id)

        workflow["status"] = ExecutionStatuses.CANCELLED
        await self.repository.save(workflow_id, workflow)

        return {
            "workflow_id": workflow_id,
            "status": workflow["status"],
        }


class WorkflowListCommand:
    def __init__(self, repository: WorkflowRepository) -> None:
        self.repository = repository

    async def execute(self, args: dict) -> dict:
        return {
            "workflows": await self.repository.list(),
        }


class WorkflowRunCommand:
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

        tasks = context["tasks"]
        graph = context["graph"]

        dependencies = {task_id: set() for task_id in tasks}

        for edge in graph["edges"]:
            dependencies[edge["target"]].add(edge["source"])

        context["statuses"] = dict.fromkeys(tasks, TaskStatuses.HOLD)
        context["task_results"] = {}

        pending = set(tasks)

        while pending:
            ready = [
                task_id
                for task_id in pending
                if all(context["statuses"][dependency] == TaskStatuses.SUCCESS for dependency in dependencies[task_id])
            ]

            blocked = [
                task_id
                for task_id in pending
                if any(context["statuses"][dependency] == TaskStatuses.ERROR for dependency in dependencies[task_id])
            ]

            for task_id in blocked:
                pending.remove(task_id)

            if not ready:
                break

            for task_id in ready:
                pending.remove(task_id)
                context["statuses"][task_id] = TaskStatuses.RUNNING

                try:
                    context["current_task_id"] = task_id
                    context["current_task"] = tasks[task_id]
                    context["task_results"][task_id] = {
                        "researcher_agent_results": None,
                        "implementer_agent_results": {},
                        "tester_agent_results": [],
                        "fixer_agent_results": [],
                    }

                    task = context["current_task"]

                    context["researcher_agent_results"] = await self.researcher_agent.run(context)
                    context["task_results"][task_id]["researcher_agent_results"] = context["researcher_agent_results"]

                    for participant in task["participants"]:
                        context["current_participant"] = participant

                        implementation_result = await self.implementer_agent.run(context)

                        context["task_results"][task_id]["implementer_agent_results"][participant["fqn"]] = (
                            implementation_result
                        )

                        context["implementer_agent_results"] = context["task_results"][task_id][
                            "implementer_agent_results"
                        ]

                    for gherkin in task["gherkins"]:
                        context["current_gherkin"] = gherkin

                        tester_result = await self.tester_agent.run(context)

                        context["task_results"][task_id]["tester_agent_results"].append(tester_result)

                        context["tester_agent_results"] = context["task_results"][task_id]["tester_agent_results"]

                        final = tester_result.get("final", {})

                        if final.get("status") != TestResultStatuses.FAILED:
                            continue

                        for fqn in gherkin["fqns"]:
                            context["current_fqn"] = fqn

                            implementation_result = context["task_results"][task_id]["implementer_agent_results"][fqn]

                            context["implementation_files"] = implementation_result.get(
                                "final",
                                {},
                            ).get("files", [])
                            context["test_files"] = final.get("files", [])
                            context["tester_agent_result"] = tester_result

                            fixer_result = await self.fixer_agent.run(context)

                            context["task_results"][task_id]["fixer_agent_results"].append(fixer_result)

                            context["fixer_agent_results"] = context["task_results"][task_id]["fixer_agent_results"]

                    context["statuses"][task_id] = TaskStatuses.SUCCESS
                    context["task_results"][task_id]["status"] = TaskStatuses.SUCCESS

                except Exception as error:
                    context["statuses"][task_id] = TaskStatuses.ERROR
                    context["task_results"][task_id]["status"] = TaskStatuses.ERROR
                    context["task_results"][task_id]["error"] = str(error)

        return context
