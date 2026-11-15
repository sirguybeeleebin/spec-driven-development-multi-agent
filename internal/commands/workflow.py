from __future__ import annotations

import json
from pathlib import Path
from time import perf_counter
from typing import Protocol

from internal.models import AgentTestResultStatus, ExecutionStatus, TaskStatus


class Agent(Protocol):
    async def run(self, context: dict) -> dict: ...


class Writer(Protocol):
    def write(self, data: bytes) -> None: ...
    async def drain(self) -> None: ...


class WorkflowRepository(Protocol):
    async def list(self) -> list[dict]: ...


class ExecutionRepository(Protocol):
    async def get(self, execution_id: str) -> dict: ...
    async def save(self, execution: dict) -> None: ...


class ListWorkflowsCommand:
    def __init__(
        self,
        repository: WorkflowRepository,
        writer: Writer,
    ) -> None:
        self.repository = repository
        self.writer = writer

    async def execute(self, inputs: dict) -> dict:
        workflows = await self.repository.list()

        self.writer.write(
            json.dumps(
                {
                    "type": "result",
                    "data": workflows,
                }
            ).encode()
            + b"\n"
        )
        await self.writer.drain()

        return {"workflows": workflows}


class CancelWorkflowCommand:
    def __init__(
        self,
        repository: ExecutionRepository,
        writer: Writer,
    ) -> None:
        self.repository = repository
        self.writer = writer

    async def execute(self, inputs: dict) -> dict:
        execution = await self.repository.get(inputs["execution_id"])

        execution["status"] = ExecutionStatus.CANCELLED
        execution["human_input_request"] = None

        await self.repository.save(execution)

        self.writer.write(
            json.dumps(
                {
                    "type": "result",
                    "data": execution,
                }
            ).encode()
            + b"\n"
        )
        await self.writer.drain()

        return execution


class RunWorkflowCommand:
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

    async def execute(self, inputs: dict) -> dict:
        root = Path(inputs["root"])
        constitution = inputs["constitution"]
        tasks = inputs["tasks"]
        graph = inputs["graph"]

        nodes = graph["nodes"]
        edges = graph["edges"]

        dependencies = {node: set() for node in nodes}

        for source, target in edges:
            if source not in dependencies or target not in dependencies:
                raise ValueError(
                    f"Graph edge references an unknown task: {source} -> {target}",
                )

            dependencies[target].add(source)

        graph_task_ids = set(dependencies)
        provided_task_ids = set(tasks)

        if graph_task_ids != provided_task_ids:
            missing = graph_task_ids - provided_task_ids
            unexpected = provided_task_ids - graph_task_ids

            raise ValueError(
                "Workflow tasks do not match graph nodes. "
                f"Missing: {sorted(missing)}. "
                f"Unexpected: {sorted(unexpected)}.",
            )

        started_at = perf_counter()

        statuses = {}
        messages = []
        metrics = []

        while len(statuses) < len(nodes):
            ready_nodes = [node for node in nodes if node not in statuses and dependencies[node].issubset(statuses)]

            if not ready_nodes:
                raise ValueError("Workflow graph contains a cycle")

            for task_id in ready_nodes:
                if any(statuses[dependency] != TaskStatus.SUCCESS for dependency in dependencies[task_id]):
                    statuses[task_id] = TaskStatus.HOLD
                    continue

                try:
                    task_started_at = perf_counter()

                    task = tasks[task_id]
                    participants = task["participants"]

                    target_participants = [
                        participant for participant in participants if participant["type"] == "target"
                    ]

                    related_interfaces = [
                        participant["interface"] for participant in participants if participant["type"] == "related"
                    ]

                    researcher_result = await self.researcher_agent.run(
                        {
                            "task_id": task["id"],
                            "goal": task["goal"],
                            "participants": participants,
                            "sequence": task["sequence"],
                        },
                    )

                    messages.extend(researcher_result.get("messages", []))
                    metrics.extend(researcher_result.get("metrics", []))

                    implementer_agent_results = {}

                    for participant in target_participants:
                        implementer_result = await self.implementer_agent.run(
                            {
                                "goal": task["goal"],
                                "current_fqn": participant["fqn"],
                                "current_interface": participant["interface"],
                                "related_interfaces": related_interfaces,
                                "sequence": task["sequence"],
                                "constitution": constitution,
                                "researcher_agent_results": researcher_result["final"],
                            },
                        )

                        implementer_agent_results[participant["fqn"]] = implementer_result

                        messages.extend(implementer_result.get("messages", []))
                        metrics.extend(implementer_result.get("metrics", []))

                    for scenario in task["gherkin"]:
                        tester_result = await self.tester_agent.run(
                            {
                                "current_gherkin": scenario,
                                "current_interfaces": participants,
                                "sequence": task["sequence"],
                            },
                        )

                        messages.extend(tester_result.get("messages", []))
                        metrics.extend(tester_result.get("metrics", []))

                        if tester_result["final"]["status"] == AgentTestResultStatus.PASSED:
                            continue

                        implementer_result = next(
                            (
                                implementer_agent_results[participant["fqn"]]
                                for participant in target_participants
                                if participant["fqn"] in scenario["fqn"]
                            ),
                            None,
                        )

                        if implementer_result is None:
                            raise ValueError(
                                "Cannot find implementer result for the failed scenario",
                            )

                        implementation_file = root / implementer_result["final"]["target_file"]
                        test_file = root / tester_result["final"]["target_file"]

                        implementation = implementation_file.read_text(encoding="utf-8")
                        test = test_file.read_text(encoding="utf-8")

                        fixer_result = await self.fixer_agent.run(
                            {
                                "current_implementation_file": str(implementation_file),
                                "current_implementation": implementation,
                                "current_test_file": str(test_file),
                                "current_test": test,
                                "tester_agent_result": tester_result["final"],
                            },
                        )

                        messages.extend(fixer_result.get("messages", []))
                        metrics.extend(fixer_result.get("metrics", []))

                    statuses[task_id] = TaskStatus.SUCCESS

                    metrics.append(
                        {
                            "name": "task_duration",
                            "value": perf_counter() - task_started_at,
                        },
                    )

                except Exception as error:
                    statuses[task_id] = TaskStatus.ERROR

                    messages.append(
                        {
                            "role": "system",
                            "content": (f"Task {task_id} failed: {type(error).__name__}: {error}"),
                        },
                    )

        metrics.append(
            {
                "name": "workflow_duration",
                "value": perf_counter() - started_at,
            },
        )

        return {
            "status": statuses,
            "messages": messages,
            "metrics": metrics,
        }
