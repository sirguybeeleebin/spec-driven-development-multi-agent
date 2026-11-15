from __future__ import annotations

from typing import Protocol

from models import TaskStatuses, TestResultStatuses


class Agent(Protocol):
    async def run(self, context: dict) -> dict: ...


class TaskRepository(Protocol):
    async def get(self, task_id: str) -> dict: ...


class TaskGraphRepository(Protocol):
    async def get(self, workflow_id: str) -> dict: ...


class ConstitutionRepository(Protocol):
    async def get(self) -> str: ...


class TaskParser(Protocol):
    def parse(self, text: str) -> dict: ...


class GraphParser(Protocol):
    def parse(self, text: str) -> dict: ...


class TaskGraphRunCommand:
    def __init__(
        self,
        task_repository: TaskRepository,
        workflow_repository: TaskGraphRepository,
        constitution_repository: ConstitutionRepository,
        task_parser: TaskParser,
        graph_parser: GraphParser,
        researcher_agent: Agent,
        implementer_agent: Agent,
        tester_agent: Agent,
        fixer_agent: Agent,
    ) -> None:
        self.task_repository = task_repository
        self.workflow_repository = workflow_repository
        self.constitution_repository = constitution_repository
        self.task_parser = task_parser
        self.graph_parser = graph_parser
        self.researcher_agent = researcher_agent
        self.implementer_agent = implementer_agent
        self.tester_agent = tester_agent
        self.fixer_agent = fixer_agent

    async def execute(self, data: dict) -> dict:
        workflow_id = data["workflow_id"]

        workflow = await self.workflow_repository.get(
            workflow_id=workflow_id,
        )

        constitution = await self.constitution_repository.get()

        graph = self.graph_parser.parse(
            text=workflow["markdown"],
        )

        tasks = graph["nodes"]

        dependencies = {task_id: set() for task_id in tasks}

        for source, target in graph["edges"]:
            dependencies[target].add(source)

        statuses = dict.fromkeys(
            tasks,
            TaskStatuses.HOLD,
        )
        results = {}

        pending = list(tasks)
        failed = set()
        blocked = set()

        context = {
            "workflow_id": workflow_id,
            "constitution": constitution,
            "statuses": statuses,
            "results": results,
        }

        await self.researcher_agent.run(
            context=context,
        )

        while pending:
            newly_blocked = [task_id for task_id in pending if dependencies[task_id] & (failed | blocked)]

            for task_id in newly_blocked:
                pending.remove(task_id)
                blocked.add(task_id)
                statuses[task_id] = TaskStatuses.HOLD

            ready = [
                task_id
                for task_id in pending
                if all(statuses[dependency] == TaskStatuses.SUCCESS for dependency in dependencies[task_id])
            ]

            if not ready:
                break

            for task_id in ready:
                pending.remove(task_id)
                statuses[task_id] = TaskStatuses.RUNNING

                try:
                    task_data = await self.task_repository.get(
                        task_id=task_id,
                    )

                    parsed_task = self.task_parser.parse(
                        text=task_data["markdown"],
                    )

                    task_context = {
                        **context,
                        "task_id": task_id,
                        "task": parsed_task,
                    }

                    researcher_result = await self.researcher_agent.run(
                        context=task_context,
                    )

                    implementer_results = {}

                    for participant in parsed_task["participants"]:
                        implementer_results[participant["fqn"]] = await self.implementer_agent.run(
                            context={
                                **task_context,
                                "participant": participant,
                                "researcher_result": researcher_result,
                                "implementer_results": implementer_results,
                            },
                        )

                    tester_results = []
                    fixer_results = []

                    for gherkin in parsed_task["gherkins"]:
                        tester_result = await self.tester_agent.run(
                            context={
                                **task_context,
                                "gherkin": gherkin,
                                "researcher_result": researcher_result,
                                "implementer_results": implementer_results,
                                "tester_results": tester_results,
                            },
                        )

                        tester_results.append(tester_result)

                        if tester_result["status"] == TestResultStatuses.FAILED.value:
                            fixer_result = await self.fixer_agent.run(
                                context={
                                    **task_context,
                                    "gherkin": gherkin,
                                    "researcher_result": researcher_result,
                                    "implementer_results": implementer_results,
                                    "tester_result": tester_result,
                                    "fixer_results": fixer_results,
                                },
                            )

                            fixer_results.append(fixer_result)

                    results[task_id] = {
                        "task_id": task_id,
                        "task": parsed_task,
                        "constitution": constitution,
                        "results": {
                            "researcher": researcher_result,
                            "implementer": implementer_results,
                            "tester": tester_results,
                            "fixer": fixer_results,
                        },
                    }

                    statuses[task_id] = TaskStatuses.SUCCESS

                except Exception:
                    statuses[task_id] = TaskStatuses.ERROR
                    failed.add(task_id)

        return {
            "workflow_id": workflow_id,
            "statuses": statuses,
            "results": results,
        }
