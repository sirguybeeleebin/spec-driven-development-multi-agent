from __future__ import annotations

import json
from pathlib import Path
from typing import Protocol

from internal.models import AgentTestResultStatus, ExecutionStatus


class Agent(Protocol):
    async def run(self, context: dict) -> dict: ...


class Writer(Protocol):
    def write(self, data: bytes) -> None: ...

    async def drain(self) -> None: ...


class TaskRepository(Protocol):
    async def list(self) -> list[dict]: ...


class ExecutionRepository(Protocol):
    async def get(self, execution_id: str) -> dict: ...

    async def save(self, execution: dict) -> None: ...


class ListTasksCommand:
    def __init__(
        self,
        repository: TaskRepository,
        writer: Writer,
    ) -> None:
        self.repository = repository
        self.writer = writer

    async def execute(self, inputs: dict) -> dict:
        tasks = await self.repository.list()

        self.writer.write(
            json.dumps(
                {
                    "type": "result",
                    "data": tasks,
                }
            ).encode()
            + b"\n"
        )
        await self.writer.drain()

        return {"tasks": tasks}


class CancelTaskCommand:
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


class RunTaskCommand:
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
        task_id = inputs["task"]["id"]
        goal = inputs["task"]["goal"]
        root = Path(inputs["root"])
        constitution = inputs["constitution"]

        participants = inputs["participants"]
        sequence = inputs["sequence"]
        gherkin = inputs["gherkin"]

        target_participants = [participant for participant in participants if participant["type"] == "target"]

        related_interfaces = [
            participant["interface"] for participant in participants if participant["type"] == "related"
        ]

        messages = []
        metrics = []

        researcher_agent_result = await self.researcher_agent.run(
            {
                "task_id": task_id,
                "goal": goal,
                "participants": participants,
                "sequence": sequence,
            },
        )

        messages.extend(researcher_agent_result["messages"])
        metrics.extend(researcher_agent_result["metrics"])

        implementer_agent_results = {}

        for participant in target_participants:
            implementer_agent_result = await self.implementer_agent.run(
                {
                    "goal": goal,
                    "current_fqn": participant["fqn"],
                    "current_interface": participant["interface"],
                    "related_interfaces": related_interfaces,
                    "sequence": sequence,
                    "constitution": constitution,
                    "researcher_agent_results": researcher_agent_result["final"],
                },
            )

            implementer_agent_results[participant["fqn"]] = implementer_agent_result

            messages.extend(implementer_agent_result["messages"])
            metrics.extend(implementer_agent_result["metrics"])

        for scenario in gherkin:
            tester_agent_result = await self.tester_agent.run(
                {
                    "current_gherkin": scenario,
                    "current_interfaces": participants,
                    "sequence": sequence,
                },
            )

            messages.extend(tester_agent_result["messages"])
            metrics.extend(tester_agent_result["metrics"])

            status = tester_agent_result["final"]["status"]

            if status == AgentTestResultStatus.PASSED:
                continue

            target_participant = next(
                participant for participant in target_participants if participant["fqn"] in scenario["fqn"]
            )

            implementer_agent_result = implementer_agent_results[target_participant["fqn"]]

            implementation_file = root / implementer_agent_result["final"]["target_file"]
            test_file = root / tester_agent_result["final"]["target_file"]

            implementation = implementation_file.read_text(encoding="utf-8")
            test = test_file.read_text(encoding="utf-8")

            fixer_agent_result = await self.fixer_agent.run(
                {
                    "current_implementation_file": str(implementation_file),
                    "current_implementation": implementation,
                    "current_test_file": str(test_file),
                    "current_test": test,
                    "tester_agent_result": tester_agent_result["final"],
                },
            )

            messages.extend(fixer_agent_result["messages"])
            metrics.extend(fixer_agent_result["metrics"])

        return {
            "messages": messages,
            "metrics": metrics,
        }
