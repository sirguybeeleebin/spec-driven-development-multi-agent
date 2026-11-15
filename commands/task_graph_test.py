from __future__ import annotations

import pytest

from commands.task_graph import TaskGraphRunCommand
from models import TaskStatuses, TestResultStatuses


class StubTaskRepository:
    def __init__(
        self,
        tasks: dict[str, dict] | None = None,
        errors: dict[str, Exception] | None = None,
    ) -> None:
        self.tasks = tasks or {}
        self.errors = errors or {}
        self.requested_task_ids: list[str] = []

    async def get(self, task_id: str) -> dict:
        self.requested_task_ids.append(task_id)

        if task_id in self.errors:
            raise self.errors[task_id]

        return self.tasks[task_id]


class StubTaskGraphRepository:
    def __init__(self, workflow: dict) -> None:
        self.workflow = workflow
        self.requested_workflow_id: str | None = None

    async def get(self, workflow_id: str) -> dict:
        self.requested_workflow_id = workflow_id
        return self.workflow


class StubConstitutionRepository:
    def __init__(self, constitution: str) -> None:
        self.constitution = constitution
        self.calls = 0

    async def get(self) -> str:
        self.calls += 1
        return self.constitution


class StubTaskParser:
    def __init__(
        self,
        tasks: dict[str, dict] | None = None,
    ) -> None:
        self.tasks = tasks or {}
        self.parsed_texts: list[str] = []

    def parse(self, text: str) -> dict:
        self.parsed_texts.append(text)
        return self.tasks[text]


class StubGraphParser:
    def __init__(self, graph: dict) -> None:
        self.graph = graph
        self.parsed_text: str | None = None

    def parse(self, text: str) -> dict:
        self.parsed_text = text
        return self.graph


class StubAgent:
    def __init__(
        self,
        results: list[dict] | None = None,
        error: Exception | None = None,
        errors: dict[int, Exception] | None = None,
    ) -> None:
        self.results = results or []
        self.error = error
        self.errors = errors or {}
        self.contexts: list[dict] = []
        self.calls = 0

    async def run(self, context: dict) -> dict:
        self.contexts.append(context)

        call_index = self.calls
        self.calls += 1

        if call_index in self.errors:
            raise self.errors[call_index]

        if self.error is not None:
            raise self.error

        return self.results[call_index]


def make_task(
    participants: list[dict] | None = None,
    gherkins: list[dict] | None = None,
) -> dict:
    return {
        "goal": "Implement feature",
        "participants": participants if participants is not None else [{"fqn": "app.Feature"}],
        "gherkins": gherkins if gherkins is not None else [{"scenario": "Feature works"}],
    }


def make_command(
    *,
    graph: dict,
    tasks: dict[str, dict] | None = None,
    task_errors: dict[str, Exception] | None = None,
    parsed_tasks: dict[str, dict] | None = None,
    constitution: str = "Project constitution",
    researcher_results: list[dict] | None = None,
    implementer_results: list[dict] | None = None,
    tester_results: list[dict] | None = None,
    fixer_results: list[dict] | None = None,
    researcher_errors: dict[int, Exception] | None = None,
    implementer_errors: dict[int, Exception] | None = None,
    tester_errors: dict[int, Exception] | None = None,
    fixer_errors: dict[int, Exception] | None = None,
) -> tuple[TaskGraphRunCommand, dict[str, object]]:
    workflow_repository = StubTaskGraphRepository(
        workflow={"markdown": "# Workflow"},
    )
    task_repository = StubTaskRepository(
        tasks=tasks,
        errors=task_errors,
    )
    constitution_repository = StubConstitutionRepository(
        constitution=constitution,
    )
    task_parser = StubTaskParser(tasks=parsed_tasks)
    graph_parser = StubGraphParser(graph=graph)

    researcher = StubAgent(
        results=researcher_results or [{}],
        errors=researcher_errors,
    )
    implementer = StubAgent(
        results=implementer_results,
        errors=implementer_errors,
    )
    tester = StubAgent(
        results=tester_results,
        errors=tester_errors,
    )
    fixer = StubAgent(
        results=fixer_results,
        errors=fixer_errors,
    )

    command = TaskGraphRunCommand(
        task_repository=task_repository,
        workflow_repository=workflow_repository,
        constitution_repository=constitution_repository,
        task_parser=task_parser,
        graph_parser=graph_parser,
        researcher_agent=researcher,
        implementer_agent=implementer,
        tester_agent=tester,
        fixer_agent=fixer,
    )

    dependencies = {
        "workflow_repository": workflow_repository,
        "task_repository": task_repository,
        "constitution_repository": constitution_repository,
        "task_parser": task_parser,
        "graph_parser": graph_parser,
        "researcher": researcher,
        "implementer": implementer,
        "tester": tester,
        "fixer": fixer,
    }

    return command, dependencies


@pytest.mark.asyncio
async def test_workflow_run_returns_workflow_id() -> None:
    command, _ = make_command(
        graph={"nodes": [], "edges": []},
    )

    result = await command.execute({"workflow_id": "workflow-1"})

    assert result["workflow_id"] == "workflow-1"


@pytest.mark.asyncio
async def test_workflow_run_loads_workflow() -> None:
    command, dependencies = make_command(
        graph={"nodes": [], "edges": []},
    )

    await command.execute({"workflow_id": "workflow-1"})

    repository = dependencies["workflow_repository"]

    assert isinstance(repository, StubTaskGraphRepository)
    assert repository.requested_workflow_id == "workflow-1"


@pytest.mark.asyncio
async def test_workflow_run_parses_workflow_markdown() -> None:
    command, dependencies = make_command(
        graph={"nodes": [], "edges": []},
    )

    await command.execute({"workflow_id": "workflow-1"})

    parser = dependencies["graph_parser"]

    assert isinstance(parser, StubGraphParser)
    assert parser.parsed_text == "# Workflow"


@pytest.mark.asyncio
async def test_workflow_run_loads_constitution() -> None:
    command, dependencies = make_command(
        graph={"nodes": [], "edges": []},
        constitution="Custom constitution",
    )

    await command.execute({"workflow_id": "workflow-1"})

    repository = dependencies["constitution_repository"]

    assert isinstance(repository, StubConstitutionRepository)
    assert repository.calls == 1


@pytest.mark.asyncio
async def test_workflow_run_with_no_nodes() -> None:
    command, dependencies = make_command(
        graph={"nodes": [], "edges": []},
    )

    result = await command.execute({"workflow_id": "workflow-1"})

    assert result == {
        "workflow_id": "workflow-1",
        "statuses": {},
        "results": {},
    }

    researcher = dependencies["researcher"]

    assert isinstance(researcher, StubAgent)
    assert researcher.calls == 1
    assert researcher.contexts[0]["statuses"] == {}
    assert researcher.contexts[0]["results"] == {}


@pytest.mark.asyncio
async def test_workflow_run_initializes_all_task_statuses() -> None:
    command, dependencies = make_command(
        graph={"nodes": [], "edges": []},
    )

    result = await command.execute({"workflow_id": "workflow-1"})

    assert result["statuses"] == {}

    researcher = dependencies["researcher"]

    assert isinstance(researcher, StubAgent)
    assert researcher.contexts[0]["statuses"] == {}


@pytest.mark.asyncio
async def test_workflow_run_executes_single_task() -> None:
    task = make_task()

    command, dependencies = make_command(
        graph={
            "nodes": ["task-1"],
            "edges": [],
        },
        tasks={
            "task-1": {"markdown": "task-1"},
        },
        parsed_tasks={"task-1": task},
        researcher_results=[{}, {"research": "done"}],
        implementer_results=[{"implementation": "done"}],
        tester_results=[{"status": "passed"}],
    )

    result = await command.execute({"workflow_id": "workflow-1"})

    assert result["statuses"]["task-1"] == TaskStatuses.SUCCESS
    assert result["results"]["task-1"]["task"] is task

    repository = dependencies["task_repository"]

    assert isinstance(repository, StubTaskRepository)
    assert repository.requested_task_ids == ["task-1"]


@pytest.mark.asyncio
async def test_workflow_run_executes_agents_in_order() -> None:
    task = make_task()

    command, dependencies = make_command(
        graph={"nodes": ["task-1"], "edges": []},
        tasks={"task-1": {"markdown": "task-1"}},
        parsed_tasks={"task-1": task},
        researcher_results=[{}, {"research": "done"}],
        implementer_results=[{"implementation": "done"}],
        tester_results=[{"status": "passed"}],
    )

    await command.execute({"workflow_id": "workflow-1"})

    researcher = dependencies["researcher"]
    implementer = dependencies["implementer"]
    tester = dependencies["tester"]

    assert isinstance(researcher, StubAgent)
    assert isinstance(implementer, StubAgent)
    assert isinstance(tester, StubAgent)

    assert researcher.calls == 2
    assert implementer.calls == 1
    assert tester.calls == 1


@pytest.mark.asyncio
async def test_workflow_run_passes_task_context_to_researcher() -> None:
    task = make_task()

    command, dependencies = make_command(
        graph={"nodes": ["task-1"], "edges": []},
        tasks={"task-1": {"markdown": "task-1"}},
        parsed_tasks={"task-1": task},
        researcher_results=[{}, {"research": "done"}],
        implementer_results=[{"implementation": "done"}],
        tester_results=[{"status": "passed"}],
    )

    await command.execute({"workflow_id": "workflow-1"})

    researcher = dependencies["researcher"]

    assert isinstance(researcher, StubAgent)

    context = researcher.contexts[1]

    assert context["workflow_id"] == "workflow-1"
    assert context["task_id"] == "task-1"
    assert context["task"] is task
    assert context["constitution"] == "Project constitution"


@pytest.mark.asyncio
async def test_workflow_run_passes_participant_context_to_implementer() -> None:
    participant = {"fqn": "app.Feature"}
    task = make_task(participants=[participant])
    implementer_result = {"implementation": "done"}

    command, dependencies = make_command(
        graph={"nodes": ["task-1"], "edges": []},
        tasks={"task-1": {"markdown": "task-1"}},
        parsed_tasks={"task-1": task},
        researcher_results=[{}, {"research": "done"}],
        implementer_results=[implementer_result],
        tester_results=[{"status": "passed"}],
    )

    await command.execute({"workflow_id": "workflow-1"})

    implementer = dependencies["implementer"]

    assert isinstance(implementer, StubAgent)

    context = implementer.contexts[0]

    assert context["task_id"] == "task-1"
    assert context["task"] is task
    assert context["participant"] is participant
    assert context["researcher_result"] == {"research": "done"}
    assert context["implementer_results"] == {
        "app.Feature": implementer_result,
    }


@pytest.mark.asyncio
async def test_workflow_run_passes_gherkin_context_to_tester() -> None:
    gherkin = {"scenario": "Feature works"}
    task = make_task(gherkins=[gherkin])
    tester_result = {"status": "passed"}

    command, dependencies = make_command(
        graph={"nodes": ["task-1"], "edges": []},
        tasks={"task-1": {"markdown": "task-1"}},
        parsed_tasks={"task-1": task},
        researcher_results=[{}, {"research": "done"}],
        implementer_results=[{"implementation": "done"}],
        tester_results=[tester_result],
    )

    await command.execute({"workflow_id": "workflow-1"})

    tester = dependencies["tester"]

    assert isinstance(tester, StubAgent)

    context = tester.contexts[0]

    assert context["task_id"] == "task-1"
    assert context["gherkin"] is gherkin
    assert context["researcher_result"] == {"research": "done"}
    assert context["implementer_results"] == {
        "app.Feature": {"implementation": "done"},
    }
    assert context["tester_results"] == [tester_result]


@pytest.mark.asyncio
async def test_workflow_run_executes_fixer_when_tester_fails() -> None:
    gherkin = {"scenario": "Feature works"}
    task = make_task(gherkins=[gherkin])
    tester_result = {
        "status": TestResultStatuses.FAILED.value,
    }
    fixer_result = {"fix": "applied"}

    command, dependencies = make_command(
        graph={"nodes": ["task-1"], "edges": []},
        tasks={"task-1": {"markdown": "task-1"}},
        parsed_tasks={"task-1": task},
        researcher_results=[{}, {"research": "done"}],
        implementer_results=[{"implementation": "done"}],
        tester_results=[tester_result],
        fixer_results=[fixer_result],
    )

    result = await command.execute({"workflow_id": "workflow-1"})

    fixer = dependencies["fixer"]

    assert isinstance(fixer, StubAgent)
    assert fixer.calls == 1

    context = fixer.contexts[0]

    assert context["task_id"] == "task-1"
    assert context["gherkin"] is gherkin
    assert context["researcher_result"] == {"research": "done"}
    assert context["implementer_results"] == {
        "app.Feature": {"implementation": "done"},
    }
    assert context["tester_result"] is tester_result
    assert context["fixer_results"] == [fixer_result]

    assert result["results"]["task-1"]["results"]["fixer"] == [
        fixer_result,
    ]


@pytest.mark.asyncio
async def test_workflow_run_does_not_execute_fixer_when_tester_passes() -> None:
    task = make_task()

    command, dependencies = make_command(
        graph={"nodes": ["task-1"], "edges": []},
        tasks={"task-1": {"markdown": "task-1"}},
        parsed_tasks={"task-1": task},
        researcher_results=[{}, {"research": "done"}],
        implementer_results=[{"implementation": "done"}],
        tester_results=[{"status": "passed"}],
    )

    result = await command.execute({"workflow_id": "workflow-1"})

    fixer = dependencies["fixer"]

    assert isinstance(fixer, StubAgent)
    assert fixer.calls == 0
    assert result["results"]["task-1"]["results"]["fixer"] == []


@pytest.mark.asyncio
async def test_workflow_run_executes_tasks_in_dependency_order() -> None:
    tasks = ["task-1", "task-2", "task-3"]
    parsed_tasks = {task_id: make_task(participants=[], gherkins=[]) for task_id in tasks}

    command, dependencies = make_command(
        graph={
            "nodes": tasks,
            "edges": [
                ("task-1", "task-2"),
                ("task-2", "task-3"),
            ],
        },
        tasks={task_id: {"markdown": task_id} for task_id in tasks},
        parsed_tasks=parsed_tasks,
        researcher_results=[
            {},
            {"task": "task-1"},
            {"task": "task-2"},
            {"task": "task-3"},
        ],
    )

    result = await command.execute({"workflow_id": "workflow-1"})

    repository = dependencies["task_repository"]

    assert isinstance(repository, StubTaskRepository)
    assert repository.requested_task_ids == tasks
    assert all(status == TaskStatuses.SUCCESS for status in result["statuses"].values())


@pytest.mark.asyncio
async def test_workflow_run_does_not_execute_dependent_task_before_dependency() -> None:
    tasks = ["task-1", "task-2"]
    parsed_tasks = {task_id: make_task(participants=[], gherkins=[]) for task_id in tasks}

    command, dependencies = make_command(
        graph={
            "nodes": tasks,
            "edges": [("task-1", "task-2")],
        },
        tasks={task_id: {"markdown": task_id} for task_id in tasks},
        parsed_tasks=parsed_tasks,
        researcher_results=[
            {},
            {"task": "task-1"},
            {"task": "task-2"},
        ],
    )

    result = await command.execute({"workflow_id": "workflow-1"})

    repository = dependencies["task_repository"]

    assert isinstance(repository, StubTaskRepository)
    assert repository.requested_task_ids == tasks
    assert result["statuses"]["task-1"] == TaskStatuses.SUCCESS
    assert result["statuses"]["task-2"] == TaskStatuses.SUCCESS


@pytest.mark.asyncio
async def test_workflow_run_blocks_dependent_tasks_after_failure() -> None:
    tasks = ["task-1", "task-2", "task-3"]
    parsed_tasks = {task_id: make_task(participants=[], gherkins=[]) for task_id in tasks}

    command, dependencies = make_command(
        graph={
            "nodes": tasks,
            "edges": [
                ("task-1", "task-2"),
                ("task-2", "task-3"),
            ],
        },
        task_errors={
            "task-1": RuntimeError("Task repository failure"),
        },
        tasks={},
        parsed_tasks=parsed_tasks,
        researcher_results=[{}],
    )

    result = await command.execute({"workflow_id": "workflow-1"})

    repository = dependencies["task_repository"]

    assert isinstance(repository, StubTaskRepository)
    assert repository.requested_task_ids == ["task-1"]
    assert result["statuses"] == {
        "task-1": TaskStatuses.ERROR,
        "task-2": TaskStatuses.HOLD,
        "task-3": TaskStatuses.HOLD,
    }
    assert result["results"] == {}


@pytest.mark.asyncio
async def test_workflow_run_continues_independent_tasks_after_failure() -> None:
    tasks = ["task-1", "task-2"]
    parsed_tasks = {task_id: make_task(participants=[], gherkins=[]) for task_id in tasks}

    command, dependencies = make_command(
        graph={
            "nodes": tasks,
            "edges": [],
        },
        tasks={
            "task-2": {"markdown": "task-2"},
        },
        task_errors={
            "task-1": RuntimeError("Task failed"),
        },
        parsed_tasks=parsed_tasks,
        researcher_results=[
            {},
            {"task": "task-2"},
        ],
    )

    result = await command.execute({"workflow_id": "workflow-1"})

    repository = dependencies["task_repository"]

    assert isinstance(repository, StubTaskRepository)
    assert repository.requested_task_ids == ["task-1", "task-2"]
    assert result["statuses"]["task-1"] == TaskStatuses.ERROR
    assert result["statuses"]["task-2"] == TaskStatuses.SUCCESS


@pytest.mark.asyncio
async def test_workflow_run_marks_task_error_when_repository_fails() -> None:
    command, _ = make_command(
        graph={"nodes": ["task-1"], "edges": []},
        task_errors={
            "task-1": RuntimeError("Repository failure"),
        },
        researcher_results=[{}],
    )

    result = await command.execute({"workflow_id": "workflow-1"})

    assert result["statuses"]["task-1"] == TaskStatuses.ERROR
    assert result["results"] == {}


@pytest.mark.asyncio
async def test_workflow_run_marks_task_error_when_parser_fails() -> None:
    command, dependencies = make_command(
        graph={"nodes": ["task-1"], "edges": []},
        tasks={"task-1": {"markdown": "task-1"}},
        researcher_results=[{}],
    )

    parser = dependencies["task_parser"]

    assert isinstance(parser, StubTaskParser)

    def raise_parse_error(text: str) -> dict:
        raise ValueError("Invalid task")

    parser.parse = raise_parse_error

    result = await command.execute({"workflow_id": "workflow-1"})

    assert result["statuses"]["task-1"] == TaskStatuses.ERROR
    assert result["results"] == {}


@pytest.mark.asyncio
async def test_workflow_run_marks_task_error_when_researcher_fails() -> None:
    command, _ = make_command(
        graph={"nodes": ["task-1"], "edges": []},
        tasks={"task-1": {"markdown": "task-1"}},
        researcher_results=[{}],
        researcher_errors={
            1: RuntimeError("Researcher failure"),
        },
    )

    result = await command.execute({"workflow_id": "workflow-1"})

    assert result["statuses"]["task-1"] == TaskStatuses.ERROR
    assert result["results"] == {}


@pytest.mark.asyncio
async def test_workflow_run_marks_task_error_when_implementer_fails() -> None:
    command, _ = make_command(
        graph={"nodes": ["task-1"], "edges": []},
        tasks={"task-1": {"markdown": "task-1"}},
        parsed_tasks={
            "task-1": make_task(
                participants=[{"fqn": "app.Feature"}],
                gherkins=[],
            ),
        },
        researcher_results=[{}, {}],
        implementer_errors={
            0: RuntimeError("Implementer failure"),
        },
    )

    result = await command.execute({"workflow_id": "workflow-1"})

    assert result["statuses"]["task-1"] == TaskStatuses.ERROR
    assert result["results"] == {}


@pytest.mark.asyncio
async def test_workflow_run_marks_task_error_when_tester_fails() -> None:
    command, _ = make_command(
        graph={"nodes": ["task-1"], "edges": []},
        tasks={"task-1": {"markdown": "task-1"}},
        parsed_tasks={"task-1": make_task()},
        researcher_results=[{}, {}],
        implementer_results=[{"implementation": "done"}],
        tester_errors={
            0: RuntimeError("Tester failure"),
        },
    )

    result = await command.execute({"workflow_id": "workflow-1"})

    assert result["statuses"]["task-1"] == TaskStatuses.ERROR
    assert result["results"] == {}


@pytest.mark.asyncio
async def test_workflow_run_marks_task_error_when_fixer_fails() -> None:
    command, _ = make_command(
        graph={"nodes": ["task-1"], "edges": []},
        tasks={"task-1": {"markdown": "task-1"}},
        parsed_tasks={"task-1": make_task()},
        researcher_results=[{}, {}],
        implementer_results=[{"implementation": "done"}],
        tester_results=[
            {"status": TestResultStatuses.FAILED.value},
        ],
        fixer_errors={
            0: RuntimeError("Fixer failure"),
        },
    )

    result = await command.execute({"workflow_id": "workflow-1"})

    assert result["statuses"]["task-1"] == TaskStatuses.ERROR
    assert result["results"] == {}


@pytest.mark.asyncio
async def test_workflow_run_returns_all_task_results() -> None:
    task = make_task(
        participants=[],
        gherkins=[],
    )
    researcher_result = {"research": "done"}

    command, _ = make_command(
        graph={"nodes": ["task-1"], "edges": []},
        tasks={"task-1": {"markdown": "task-1"}},
        parsed_tasks={"task-1": task},
        researcher_results=[{}, researcher_result],
    )

    result = await command.execute({"workflow_id": "workflow-1"})

    assert result == {
        "workflow_id": "workflow-1",
        "statuses": {
            "task-1": TaskStatuses.SUCCESS,
        },
        "results": {
            "task-1": {
                "task_id": "task-1",
                "task": task,
                "constitution": "Project constitution",
                "results": {
                    "researcher": researcher_result,
                    "implementer": {},
                    "tester": [],
                    "fixer": [],
                },
            },
        },
    }


@pytest.mark.asyncio
async def test_workflow_run_with_no_participants() -> None:
    task = make_task(
        participants=[],
        gherkins=[{"scenario": "Feature works"}],
    )

    command, dependencies = make_command(
        graph={"nodes": ["task-1"], "edges": []},
        tasks={"task-1": {"markdown": "task-1"}},
        parsed_tasks={"task-1": task},
        researcher_results=[{}, {"research": "done"}],
        tester_results=[{"status": "passed"}],
    )

    result = await command.execute({"workflow_id": "workflow-1"})

    implementer = dependencies["implementer"]
    tester = dependencies["tester"]
    fixer = dependencies["fixer"]

    assert isinstance(implementer, StubAgent)
    assert isinstance(tester, StubAgent)
    assert isinstance(fixer, StubAgent)

    assert implementer.calls == 0
    assert tester.calls == 1
    assert fixer.calls == 0
    assert result["statuses"]["task-1"] == TaskStatuses.SUCCESS


@pytest.mark.asyncio
async def test_workflow_run_with_no_gherkins() -> None:
    task = make_task(
        participants=[{"fqn": "app.Feature"}],
        gherkins=[],
    )

    command, dependencies = make_command(
        graph={"nodes": ["task-1"], "edges": []},
        tasks={"task-1": {"markdown": "task-1"}},
        parsed_tasks={"task-1": task},
        researcher_results=[{}, {"research": "done"}],
        implementer_results=[{"implementation": "done"}],
    )

    result = await command.execute({"workflow_id": "workflow-1"})

    implementer = dependencies["implementer"]
    tester = dependencies["tester"]
    fixer = dependencies["fixer"]

    assert isinstance(implementer, StubAgent)
    assert isinstance(tester, StubAgent)
    assert isinstance(fixer, StubAgent)

    assert implementer.calls == 1
    assert tester.calls == 0
    assert fixer.calls == 0
    assert result["statuses"]["task-1"] == TaskStatuses.SUCCESS
