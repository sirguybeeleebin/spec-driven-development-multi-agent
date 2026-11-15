from __future__ import annotations

import pytest

from commands.task import TaskAddCommand, TaskRunCommand
from models import Agents, TestResultStatuses


class StubSpecificationRepository:
    def __init__(self, specification: dict) -> None:
        self.specification = specification
        self.requested_specification_id: str | None = None

    async def get(self, specification_id: str) -> dict:
        self.requested_specification_id = specification_id
        return self.specification


class StubTaskRepository:
    def __init__(self, task: dict | None = None) -> None:
        self.task = task
        self.added_task_id: str | None = None
        self.added_markdown: str | None = None
        self.requested_task_id: str | None = None

    async def get(self, task_id: str) -> dict:
        self.requested_task_id = task_id
        assert self.task is not None
        return self.task

    async def add(self, task_id: str, markdown: str) -> None:
        self.added_task_id = task_id
        self.added_markdown = markdown


class StubConstitutionRepository:
    def __init__(self, constitution: str) -> None:
        self.constitution = constitution
        self.calls = 0

    async def get(self) -> str:
        self.calls += 1
        return self.constitution


class StubTaskParser:
    def __init__(self, task: dict) -> None:
        self.task = task
        self.parsed_text: str | None = None

    def parse(self, text: str) -> dict:
        self.parsed_text = text
        return self.task


class StubComposer:
    def __init__(self, markdown: str) -> None:
        self.markdown = markdown
        self.composed_data: dict | None = None

    def compose(self, data: dict) -> str:
        self.composed_data = data
        return self.markdown


class StubAgent:
    def __init__(self, results: list[dict] | None = None) -> None:
        self.results = results or []
        self.contexts: list[dict] = []
        self.calls = 0

    async def run(self, context: dict) -> dict:
        self.contexts.append(context)
        result = self.results[self.calls]
        self.calls += 1
        return result


class InitialContextAgent:
    def __init__(self) -> None:
        self.context: dict | None = None

    async def run(self, context: dict) -> dict:
        self.context = {
            **context,
            "results": {
                Agents.RESEARCHER: context["results"][Agents.RESEARCHER].copy(),
                Agents.IMPLEMENTER: context["results"][Agents.IMPLEMENTER].copy(),
                Agents.TESTER: context["results"][Agents.TESTER].copy(),
                Agents.FIXER: context["results"][Agents.FIXER].copy(),
            },
        }
        return {"research": "done"}


def make_task(
    participants: list[dict] | None = None,
    gherkins: list[dict] | None = None,
) -> dict:
    return {
        "goal": "Implement user management",
        "participants": participants
        if participants is not None
        else [
            {
                "fqn": "app.users.UserService",
                "role": "target",
            },
        ],
        "gherkins": gherkins
        if gherkins is not None
        else [
            {
                "scenario": "Create user",
            },
        ],
    }


def make_agent_result(files: dict | None = None) -> dict:
    return {
        "final": {
            "files": files or {},
        },
    }


def make_tester_result(
    status: str,
    files: dict | None = None,
) -> dict:
    return {
        "final": {
            "status": status,
            "files": files or {},
        },
    }


@pytest.mark.asyncio
async def test_task_add_composes_and_adds_task() -> None:
    specification = {
        "id": "specification-1",
        "name": "User Management",
    }
    markdown = "# User Management"

    specification_repository = StubSpecificationRepository(
        specification=specification,
    )
    task_repository = StubTaskRepository()
    specification_composer = StubComposer(
        markdown=markdown,
    )

    command = TaskAddCommand(
        specification_repository=specification_repository,
        task_repository=task_repository,
        specification_composer=specification_composer,
    )

    result = await command.execute(
        {
            "specification_id": "specification-1",
        }
    )

    assert result == {
        "task_id": "specification-1",
        "added": True,
    }
    assert specification_repository.requested_specification_id == "specification-1"
    assert specification_composer.composed_data is specification
    assert task_repository.added_task_id == "specification-1"
    assert task_repository.added_markdown == markdown


@pytest.mark.asyncio
async def test_task_run_executes_researcher() -> None:
    task = make_task()
    task_repository = StubTaskRepository(
        task={"markdown": "# User Management"},
    )
    constitution_repository = StubConstitutionRepository(
        constitution="Follow project conventions",
    )
    task_parser = StubTaskParser(task=task)

    researcher = StubAgent(results=[{"research": "Research completed"}])
    implementer = StubAgent(results=[make_agent_result()])
    tester = StubAgent(results=[make_tester_result("passed")])
    fixer = StubAgent()

    command = TaskRunCommand(
        task_repository=task_repository,
        constitution_repository=constitution_repository,
        task_parser=task_parser,
        researcher_agent=researcher,
        implementer_agent=implementer,
        tester_agent=tester,
        fixer_agent=fixer,
    )

    result = await command.execute({"task_id": "task-1"})

    assert result["task_id"] == "task-1"
    assert result["task"] is task
    assert result["constitution"] == "Follow project conventions"
    assert result["results"][Agents.RESEARCHER] == {
        "research": "Research completed",
    }
    assert task_repository.requested_task_id == "task-1"
    assert task_parser.parsed_text == "# User Management"
    assert constitution_repository.calls == 1
    assert researcher.calls == 1
    assert implementer.calls == 1
    assert tester.calls == 1
    assert fixer.calls == 0


@pytest.mark.asyncio
async def test_task_run_passes_initial_context_to_researcher() -> None:
    task = make_task()
    constitution = "Project constitution"

    task_repository = StubTaskRepository(
        task={"markdown": "# Task"},
    )
    constitution_repository = StubConstitutionRepository(
        constitution=constitution,
    )
    task_parser = StubTaskParser(task=task)

    researcher = InitialContextAgent()
    implementer = StubAgent(results=[make_agent_result()])
    tester = StubAgent(results=[make_tester_result("passed")])
    fixer = StubAgent()

    command = TaskRunCommand(
        task_repository=task_repository,
        constitution_repository=constitution_repository,
        task_parser=task_parser,
        researcher_agent=researcher,
        implementer_agent=implementer,
        tester_agent=tester,
        fixer_agent=fixer,
    )

    await command.execute({"task_id": "task-1"})

    assert researcher.context is not None
    assert researcher.context["task_id"] == "task-1"
    assert researcher.context["task"] is task
    assert researcher.context["constitution"] == constitution
    assert researcher.context["results"] == {
        Agents.RESEARCHER: {},
        Agents.IMPLEMENTER: {},
        Agents.TESTER: [],
        Agents.FIXER: [],
    }


@pytest.mark.asyncio
async def test_task_run_passes_participant_to_implementer() -> None:
    participant = {
        "fqn": "app.users.UserService",
        "role": "target",
    }
    task = make_task(participants=[participant])

    task_repository = StubTaskRepository(task={"markdown": "# Task"})
    constitution_repository = StubConstitutionRepository("Constitution")
    task_parser = StubTaskParser(task=task)

    researcher = StubAgent(results=[{}])
    implementer = StubAgent(results=[make_agent_result()])
    tester = StubAgent(results=[make_tester_result("passed")])
    fixer = StubAgent()

    command = TaskRunCommand(
        task_repository=task_repository,
        constitution_repository=constitution_repository,
        task_parser=task_parser,
        researcher_agent=researcher,
        implementer_agent=implementer,
        tester_agent=tester,
        fixer_agent=fixer,
    )

    await command.execute({"task_id": "task-1"})

    assert implementer.contexts[0]["current_participant"] is participant


@pytest.mark.asyncio
async def test_task_run_passes_gherkin_and_implementation_files_to_tester() -> None:
    participant = {
        "fqn": "app.users.UserService",
        "role": "target",
    }
    gherkin = {"scenario": "Create user"}
    implementation_files = {
        "src/users.py": "class UserService: ...",
    }
    task = make_task(
        participants=[participant],
        gherkins=[gherkin],
    )

    task_repository = StubTaskRepository(task={"markdown": "# Task"})
    constitution_repository = StubConstitutionRepository("Constitution")
    task_parser = StubTaskParser(task=task)

    researcher = StubAgent(results=[{}])
    implementer = StubAgent(
        results=[make_agent_result(files=implementation_files)],
    )
    tester = StubAgent(results=[make_tester_result("passed")])
    fixer = StubAgent()

    command = TaskRunCommand(
        task_repository=task_repository,
        constitution_repository=constitution_repository,
        task_parser=task_parser,
        researcher_agent=researcher,
        implementer_agent=implementer,
        tester_agent=tester,
        fixer_agent=fixer,
    )

    await command.execute({"task_id": "task-1"})

    context = tester.contexts[0]

    assert context["current_participant"] is participant
    assert context["current_gherkin"] is gherkin
    assert context["implementation_files"] is implementation_files


@pytest.mark.asyncio
async def test_task_run_executes_fixer_when_tester_fails() -> None:
    participant = {
        "fqn": "app.users.UserService",
        "role": "target",
    }
    gherkin = {"scenario": "Create user"}
    implementation_files = {
        "src/users.py": "class UserService: ...",
    }
    test_files = {
        "tests/test_users.py": "def test_create_user(): ...",
    }
    tester_result = {
        "final": {
            "status": TestResultStatuses.FAILED.value,
            "files": test_files,
        },
    }
    fixer_result = {
        "final": {
            "files": implementation_files,
        },
    }
    task = make_task(
        participants=[participant],
        gherkins=[gherkin],
    )

    task_repository = StubTaskRepository(task={"markdown": "# Task"})
    constitution_repository = StubConstitutionRepository("Constitution")
    task_parser = StubTaskParser(task=task)

    researcher = StubAgent(results=[{}])
    implementer = StubAgent(
        results=[make_agent_result(files=implementation_files)],
    )
    tester = StubAgent(results=[tester_result])
    fixer = StubAgent(results=[fixer_result])

    command = TaskRunCommand(
        task_repository=task_repository,
        constitution_repository=constitution_repository,
        task_parser=task_parser,
        researcher_agent=researcher,
        implementer_agent=implementer,
        tester_agent=tester,
        fixer_agent=fixer,
    )

    result = await command.execute({"task_id": "task-1"})

    context = fixer.contexts[0]

    assert context["current_participant"] is participant
    assert context["current_gherkin"] is gherkin
    assert context["current_fqn"] == participant["fqn"]
    assert context["implementation_files"] is implementation_files
    assert context["test_files"] is test_files
    assert context["tester_agent_result"] is tester_result
    assert fixer.calls == 1
    assert result["results"][Agents.FIXER] == [fixer_result]


@pytest.mark.asyncio
async def test_task_run_does_not_execute_fixer_when_tester_passes() -> None:
    task = make_task()

    task_repository = StubTaskRepository(task={"markdown": "# Task"})
    constitution_repository = StubConstitutionRepository("Constitution")
    task_parser = StubTaskParser(task=task)

    researcher = StubAgent(results=[{}])
    implementer = StubAgent(results=[make_agent_result()])
    tester = StubAgent(results=[make_tester_result("passed")])
    fixer = StubAgent()

    command = TaskRunCommand(
        task_repository=task_repository,
        constitution_repository=constitution_repository,
        task_parser=task_parser,
        researcher_agent=researcher,
        implementer_agent=implementer,
        tester_agent=tester,
        fixer_agent=fixer,
    )

    result = await command.execute({"task_id": "task-1"})

    assert fixer.calls == 0
    assert result["results"][Agents.FIXER] == []


@pytest.mark.asyncio
async def test_task_run_executes_agents_for_each_participant_and_gherkin() -> None:
    participants = [
        {"fqn": "app.users.UserService"},
        {"fqn": "app.users.UserRepository"},
    ]
    gherkins = [
        {"scenario": "Create user"},
        {"scenario": "Delete user"},
    ]
    task = make_task(
        participants=participants,
        gherkins=gherkins,
    )

    task_repository = StubTaskRepository(task={"markdown": "# Task"})
    constitution_repository = StubConstitutionRepository("Constitution")
    task_parser = StubTaskParser(task=task)

    researcher = StubAgent(results=[{}])
    implementer = StubAgent(
        results=[
            make_agent_result(),
            make_agent_result(),
        ],
    )
    tester = StubAgent(
        results=[
            make_tester_result("passed"),
            make_tester_result("passed"),
            make_tester_result("passed"),
            make_tester_result("passed"),
        ],
    )
    fixer = StubAgent()

    command = TaskRunCommand(
        task_repository=task_repository,
        constitution_repository=constitution_repository,
        task_parser=task_parser,
        researcher_agent=researcher,
        implementer_agent=implementer,
        tester_agent=tester,
        fixer_agent=fixer,
    )

    result = await command.execute({"task_id": "task-1"})

    assert researcher.calls == 1
    assert implementer.calls == 2
    assert tester.calls == 4
    assert fixer.calls == 0

    assert list(result["results"][Agents.IMPLEMENTER]) == [
        "app.users.UserService",
        "app.users.UserRepository",
    ]
    assert len(result["results"][Agents.TESTER]) == 4


@pytest.mark.asyncio
async def test_task_run_executes_fixer_only_for_failed_gherkin() -> None:
    task = make_task(
        participants=[{"fqn": "app.users.UserService"}],
        gherkins=[
            {"scenario": "Create user"},
            {"scenario": "Delete user"},
        ],
    )

    task_repository = StubTaskRepository(task={"markdown": "# Task"})
    constitution_repository = StubConstitutionRepository("Constitution")
    task_parser = StubTaskParser(task=task)

    researcher = StubAgent(results=[{}])
    implementer = StubAgent(results=[make_agent_result()])
    tester = StubAgent(
        results=[
            make_tester_result("passed"),
            make_tester_result(
                TestResultStatuses.FAILED.value,
                files={"tests/test_delete.py": "def test_delete(): ..."},
            ),
        ],
    )
    fixer = StubAgent(results=[make_agent_result()])

    command = TaskRunCommand(
        task_repository=task_repository,
        constitution_repository=constitution_repository,
        task_parser=task_parser,
        researcher_agent=researcher,
        implementer_agent=implementer,
        tester_agent=tester,
        fixer_agent=fixer,
    )

    result = await command.execute({"task_id": "task-1"})

    assert tester.calls == 2
    assert fixer.calls == 1
    assert len(result["results"][Agents.TESTER]) == 2
    assert len(result["results"][Agents.FIXER]) == 1


@pytest.mark.asyncio
async def test_task_run_returns_all_results() -> None:
    task = make_task()
    researcher_result = {"research": "completed"}
    implementer_result = make_agent_result()
    tester_result = make_tester_result("passed")

    task_repository = StubTaskRepository(task={"markdown": "# Task"})
    constitution_repository = StubConstitutionRepository("Constitution")
    task_parser = StubTaskParser(task=task)

    researcher = StubAgent(results=[researcher_result])
    implementer = StubAgent(results=[implementer_result])
    tester = StubAgent(results=[tester_result])
    fixer = StubAgent()

    command = TaskRunCommand(
        task_repository=task_repository,
        constitution_repository=constitution_repository,
        task_parser=task_parser,
        researcher_agent=researcher,
        implementer_agent=implementer,
        tester_agent=tester,
        fixer_agent=fixer,
    )

    result = await command.execute({"task_id": "task-1"})

    assert result == {
        "task_id": "task-1",
        "task": task,
        "constitution": "Constitution",
        "results": {
            Agents.RESEARCHER: researcher_result,
            Agents.IMPLEMENTER: {
                "app.users.UserService": implementer_result,
            },
            Agents.TESTER: [tester_result],
            Agents.FIXER: [],
        },
    }


@pytest.mark.asyncio
async def test_task_run_with_no_participants() -> None:
    task = make_task(
        participants=[],
        gherkins=[{"scenario": "Create user"}],
    )

    task_repository = StubTaskRepository(task={"markdown": "# Task"})
    constitution_repository = StubConstitutionRepository("Constitution")
    task_parser = StubTaskParser(task=task)

    researcher = StubAgent(results=[{"research": "completed"}])
    implementer = StubAgent()
    tester = StubAgent()
    fixer = StubAgent()

    command = TaskRunCommand(
        task_repository=task_repository,
        constitution_repository=constitution_repository,
        task_parser=task_parser,
        researcher_agent=researcher,
        implementer_agent=implementer,
        tester_agent=tester,
        fixer_agent=fixer,
    )

    result = await command.execute({"task_id": "task-1"})

    assert researcher.calls == 1
    assert implementer.calls == 0
    assert tester.calls == 0
    assert fixer.calls == 0
    assert result["results"][Agents.IMPLEMENTER] == {}
    assert result["results"][Agents.TESTER] == []
    assert result["results"][Agents.FIXER] == []


@pytest.mark.asyncio
async def test_task_run_with_no_gherkins() -> None:
    task = make_task(gherkins=[])

    task_repository = StubTaskRepository(task={"markdown": "# Task"})
    constitution_repository = StubConstitutionRepository("Constitution")
    task_parser = StubTaskParser(task=task)

    researcher = StubAgent(results=[{}])
    implementer = StubAgent(results=[make_agent_result()])
    tester = StubAgent()
    fixer = StubAgent()

    command = TaskRunCommand(
        task_repository=task_repository,
        constitution_repository=constitution_repository,
        task_parser=task_parser,
        researcher_agent=researcher,
        implementer_agent=implementer,
        tester_agent=tester,
        fixer_agent=fixer,
    )

    result = await command.execute({"task_id": "task-1"})

    assert researcher.calls == 1
    assert implementer.calls == 1
    assert tester.calls == 0
    assert fixer.calls == 0
    assert result["results"][Agents.TESTER] == []
