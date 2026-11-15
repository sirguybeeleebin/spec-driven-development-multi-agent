from __future__ import annotations

from typing import Protocol

from models import Agents, TestResultStatuses


class Agent(Protocol):
    async def run(self, context: dict) -> dict: ...


class TaskRepository(Protocol):
    async def get(self, task_id: str) -> dict: ...

    async def add(self, task_id: str, markdown: str) -> None: ...


class SpecificationRepository(Protocol):
    async def get(self, specification_id: str) -> dict: ...


class ConstitutionRepository(Protocol):
    async def get(self) -> str: ...


class TaskParser(Protocol):
    def parse(self, text: str) -> dict: ...


class Composer(Protocol):
    def compose(self, data: dict) -> str: ...


class TaskAddCommand:
    def __init__(
        self,
        specification_repository: SpecificationRepository,
        task_repository: TaskRepository,
        specification_composer: Composer,
    ) -> None:
        self.specification_repository = specification_repository
        self.task_repository = task_repository
        self.specification_composer = specification_composer

    async def execute(self, data: dict) -> dict:
        specification_id = data["specification_id"]

        specification = await self.specification_repository.get(
            specification_id=specification_id,
        )
        markdown = self.specification_composer.compose(
            data=specification,
        )

        await self.task_repository.add(
            task_id=specification_id,
            markdown=markdown,
        )

        return {
            "task_id": specification_id,
            "added": True,
        }


class TaskRunCommand:
    def __init__(
        self,
        task_repository: TaskRepository,
        constitution_repository: ConstitutionRepository,
        task_parser: TaskParser,
        researcher_agent: Agent,
        implementer_agent: Agent,
        tester_agent: Agent,
        fixer_agent: Agent,
    ) -> None:
        self.task_repository = task_repository
        self.constitution_repository = constitution_repository
        self.task_parser = task_parser
        self.researcher_agent = researcher_agent
        self.implementer_agent = implementer_agent
        self.tester_agent = tester_agent
        self.fixer_agent = fixer_agent

    async def execute(self, data: dict) -> dict:
        task_id = data["task_id"]

        task_data = await self.task_repository.get(
            task_id=task_id,
        )
        task = self.task_parser.parse(
            text=task_data["markdown"],
        )
        constitution = await self.constitution_repository.get()

        context = {
            "task_id": task_id,
            "task": task,
            "constitution": constitution,
            "results": {
                Agents.RESEARCHER: {},
                Agents.IMPLEMENTER: {},
                Agents.TESTER: [],
                Agents.FIXER: [],
            },
        }

        researcher_result = await self.researcher_agent.run(
            context=context,
        )
        context["results"][Agents.RESEARCHER] = researcher_result

        for participant in task["participants"]:
            fqn = participant["fqn"]

            implementer_result = await self.implementer_agent.run(
                context=context | {"current_participant": participant},
            )
            context["results"][Agents.IMPLEMENTER][fqn] = implementer_result

            implementation_files = implementer_result["final"]["files"]

            for gherkin in task["gherkins"]:
                tester_result = await self.tester_agent.run(
                    context=context
                    | {
                        "current_participant": participant,
                        "current_gherkin": gherkin,
                        "implementation_files": implementation_files,
                    },
                )
                context["results"][Agents.TESTER].append(tester_result)

                final = tester_result["final"]

                if final["status"] != TestResultStatuses.FAILED:
                    continue

                fixer_result = await self.fixer_agent.run(
                    context=context
                    | {
                        "current_participant": participant,
                        "current_gherkin": gherkin,
                        "current_fqn": fqn,
                        "implementation_files": implementation_files,
                        "test_files": final["files"],
                        "tester_agent_result": tester_result,
                    },
                )
                context["results"][Agents.FIXER].append(fixer_result)

        return {
            "task_id": task_id,
            "task": task,
            "constitution": constitution,
            "results": context["results"],
        }
