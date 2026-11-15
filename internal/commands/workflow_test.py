from __future__ import annotations

from copy import deepcopy
from typing import Any
from unittest.mock import AsyncMock

import pytest

from internal.commands.workflow import WorkflowRunCommand
from internal.models import TaskStatuses, TestResultStatuses


class FakeAgent:
    def __init__(
        self,
        results: list[dict[str, Any]] | None = None,
    ) -> None:
        self.results = list(results or [])
        self.calls: list[dict[str, Any]] = []
        self.contexts: list[dict[str, Any]] = []

    async def run(self, context: dict) -> dict:
        self.contexts.append(context)
        self.calls.append(deepcopy(context))

        if not self.results:
            return {}

        return deepcopy(self.results.pop(0))


class FakeTaskRepository:
    def __init__(self, tasks: dict[str, dict[str, Any]]) -> None:
        self.tasks = deepcopy(tasks)
        self.requested_ids: list[str] = []

    def get(self, task_id: str) -> dict[str, Any]:
        self.requested_ids.append(task_id)
        return deepcopy(self.tasks[task_id])


class FailingTaskRepository(FakeTaskRepository):
    def __init__(
        self,
        tasks: dict[str, dict[str, Any]],
        error: str,
    ) -> None:
        super().__init__(tasks)
        self.error = error

    def get(self, task_id: str) -> dict[str, Any]:
        self.requested_ids.append(task_id)
        raise RuntimeError(self.error)


class FakeWorkflowRepository:
    def __init__(self, workflow: dict[str, Any]) -> None:
        self.workflow = deepcopy(workflow)
        self.requested_ids: list[str] = []

    def get(self, workflow_id: str) -> dict[str, Any]:
        self.requested_ids.append(workflow_id)
        return deepcopy(self.workflow)


class FakeTaskParser:
    def __init__(self, task: dict[str, Any]) -> None:
        self.task = deepcopy(task)
        self.parsed_texts: list[str] = []

    def parse(self, text: str) -> dict[str, Any]:
        self.parsed_texts.append(text)
        return deepcopy(self.task)


class FakeGraphParser:
    def __init__(self, graph: dict[str, Any]) -> None:
        self.graph = deepcopy(graph)
        self.parsed_texts: list[str] = []

    def parse(self, text: str) -> dict[str, Any]:
        self.parsed_texts.append(text)
        return deepcopy(self.graph)


@pytest.fixture
def parsed_task() -> dict[str, Any]:
    return {
        "goal": "Implement shopping cart",
        "participants": [
            {
                "fqn": "shop.cart.Cart",
                "role": "target",
                "interface": "class Cart: ...",
            },
            {
                "fqn": "shop.cart.Item",
                "role": "related",
                "interface": "class Item: ...",
            },
        ],
        "gherkins": [
            {
                "given": "An empty cart",
                "when": "An item is added",
                "then": "The cart contains the item",
            },
            {
                "given": "A cart with an item",
                "when": "The item is removed",
                "then": "The cart becomes empty",
            },
        ],
    }


@pytest.fixture
def workflow() -> dict[str, Any]:
    return {
        "id": "workflow-1",
        "tasks": ["task-1", "task-2"],
        "graph": "task-1 --> task-2",
    }


@pytest.fixture
def tasks() -> dict[str, dict[str, Any]]:
    return {
        "task-1": {
            "markdown": "# Task 1",
        },
        "task-2": {
            "markdown": "# Task 2",
        },
    }


@pytest.fixture
def task_repository(
    tasks: dict[str, dict[str, Any]],
) -> FakeTaskRepository:
    return FakeTaskRepository(tasks)


@pytest.fixture
def workflow_repository(
    workflow: dict[str, Any],
) -> FakeWorkflowRepository:
    return FakeWorkflowRepository(workflow)


@pytest.fixture
def constitution_repository() -> AsyncMock:
    repository = AsyncMock()
    repository.get.return_value = "# Constitution"
    return repository


@pytest.fixture
def task_parser(
    parsed_task: dict[str, Any],
) -> FakeTaskParser:
    return FakeTaskParser(parsed_task)


@pytest.fixture
def graph_parser() -> FakeGraphParser:
    return FakeGraphParser(
        {
            "nodes": ["task-1", "task-2"],
            "edges": [("task-1", "task-2")],
        }
    )


@pytest.fixture
def agents() -> dict[str, FakeAgent]:
    return {
        "researcher": FakeAgent(
            [
                {"findings": ["Research complete"]},
                {"findings": ["Task 1 research"]},
                {"findings": ["Task 2 research"]},
            ]
        ),
        "implementer": FakeAgent(
            [
                {"files": ["cart.py"]},
                {"files": ["item.py"]},
                {"files": ["cart.py"]},
                {"files": ["item.py"]},
            ]
        ),
        "tester": FakeAgent(
            [
                {"status": "PASSED", "files": ["test_add.py"]},
                {
                    "status": TestResultStatuses.FAILED.value,
                    "files": ["test_remove.py"],
                },
                {"status": "PASSED", "files": ["test_add.py"]},
                {"status": "PASSED", "files": ["test_remove.py"]},
                {"status": "PASSED", "files": ["test_add.py"]},
                {"status": "PASSED", "files": ["test_remove.py"]},
                {"status": "PASSED", "files": ["test_add.py"]},
                {"status": "PASSED", "files": ["test_remove.py"]},
            ]
        ),
        "fixer": FakeAgent(
            [
                {"files": ["cart.py"], "status": "FIXED"},
            ]
        ),
    }


@pytest.fixture
def command(
    task_repository: FakeTaskRepository,
    workflow_repository: FakeWorkflowRepository,
    constitution_repository: AsyncMock,
    task_parser: FakeTaskParser,
    graph_parser: FakeGraphParser,
    agents: dict[str, FakeAgent],
) -> WorkflowRunCommand:
    return WorkflowRunCommand(
        task_repository=task_repository,
        workflow_repository=workflow_repository,
        constitution_repository=constitution_repository,
        task_parser=task_parser,
        graph_parser=graph_parser,
        researcher_agent=agents["researcher"],
        implementer_agent=agents["implementer"],
        tester_agent=agents["tester"],
        fixer_agent=agents["fixer"],
    )


# ---------------------------------------------------------------------------
# Workflow initialization
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_workflow_run_returns_workflow_id(
    command: WorkflowRunCommand,
) -> None:
    result = await command.execute(
        {
            "workflow_id": "workflow-1",
        }
    )

    assert result["workflow_id"] == "workflow-1"


@pytest.mark.asyncio
async def test_workflow_run_loads_workflow(
    command: WorkflowRunCommand,
    workflow_repository: FakeWorkflowRepository,
) -> None:
    await command.execute(
        {
            "workflow_id": "workflow-1",
        }
    )

    assert workflow_repository.requested_ids == ["workflow-1"]


@pytest.mark.asyncio
async def test_workflow_run_loads_constitution_once(
    command: WorkflowRunCommand,
    constitution_repository: AsyncMock,
) -> None:
    await command.execute(
        {
            "workflow_id": "workflow-1",
        }
    )

    constitution_repository.get.assert_awaited_once_with()


@pytest.mark.asyncio
async def test_workflow_run_parses_graph(
    command: WorkflowRunCommand,
    graph_parser: FakeGraphParser,
) -> None:
    await command.execute(
        {
            "workflow_id": "workflow-1",
        }
    )

    assert graph_parser.parsed_texts == ["task-1 --> task-2"]


@pytest.mark.asyncio
async def test_workflow_run_parses_each_task(
    command: WorkflowRunCommand,
    task_parser: FakeTaskParser,
) -> None:
    await command.execute(
        {
            "workflow_id": "workflow-1",
        }
    )

    assert task_parser.parsed_texts == [
        "# Task 1",
        "# Task 2",
    ]


# ---------------------------------------------------------------------------
# Initial researcher
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_workflow_run_calls_initial_researcher(
    command: WorkflowRunCommand,
    agents: dict[str, FakeAgent],
) -> None:
    await command.execute(
        {
            "workflow_id": "workflow-1",
        }
    )

    researcher = agents["researcher"]

    assert len(researcher.calls) == 3

    initial_context = researcher.calls[0]

    assert initial_context["workflow_id"] == "workflow-1"
    assert initial_context["constitution"] == "# Constitution"
    assert initial_context["statuses"] == {
        "task-1": TaskStatuses.HOLD,
        "task-2": TaskStatuses.HOLD,
    }
    assert initial_context["results"] == {}


# ---------------------------------------------------------------------------
# Task execution
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_workflow_run_executes_tasks(
    command: WorkflowRunCommand,
    task_repository: FakeTaskRepository,
) -> None:
    await command.execute(
        {
            "workflow_id": "workflow-1",
        }
    )

    assert task_repository.requested_ids == [
        "task-1",
        "task-2",
    ]


@pytest.mark.asyncio
async def test_workflow_run_executes_dependencies_in_order(
    workflow_repository: FakeWorkflowRepository,
    task_repository: FakeTaskRepository,
    constitution_repository: AsyncMock,
    task_parser: FakeTaskParser,
) -> None:
    workflow_repository.workflow["tasks"] = [
        "task-2",
        "task-1",
    ]

    graph_parser = FakeGraphParser(
        {
            "nodes": ["task-1", "task-2"],
            "edges": [("task-1", "task-2")],
        }
    )

    agents = {
        "researcher": FakeAgent([{}, {}, {}]),
        "implementer": FakeAgent(
            [
                {"files": ["cart.py"]},
                {"files": ["item.py"]},
                {"files": ["cart.py"]},
                {"files": ["item.py"]},
            ]
        ),
        "tester": FakeAgent(
            [
                {"status": "PASSED", "files": []},
                {"status": "PASSED", "files": []},
                {"status": "PASSED", "files": []},
                {"status": "PASSED", "files": []},
            ]
        ),
        "fixer": FakeAgent(),
    }

    command = WorkflowRunCommand(
        task_repository=task_repository,
        workflow_repository=workflow_repository,
        constitution_repository=constitution_repository,
        task_parser=task_parser,
        graph_parser=graph_parser,
        researcher_agent=agents["researcher"],
        implementer_agent=agents["implementer"],
        tester_agent=agents["tester"],
        fixer_agent=agents["fixer"],
    )

    result = await command.execute(
        {
            "workflow_id": "workflow-1",
        }
    )

    assert task_repository.requested_ids == [
        "task-1",
        "task-2",
    ]
    assert list(result["results"]) == [
        "task-1",
        "task-2",
    ]


@pytest.mark.asyncio
async def test_workflow_run_preserves_independent_task_order(
    workflow_repository: FakeWorkflowRepository,
    task_repository: FakeTaskRepository,
    constitution_repository: AsyncMock,
    task_parser: FakeTaskParser,
) -> None:
    workflow_repository.workflow["tasks"] = [
        "task-2",
        "task-1",
    ]

    graph_parser = FakeGraphParser(
        {
            "nodes": ["task-1", "task-2"],
            "edges": [],
        }
    )

    agents = {
        "researcher": FakeAgent([{}, {}, {}]),
        "implementer": FakeAgent(
            [
                {"files": ["cart.py"]},
                {"files": ["item.py"]},
                {"files": ["cart.py"]},
                {"files": ["item.py"]},
            ]
        ),
        "tester": FakeAgent(
            [
                {"status": "PASSED", "files": []},
                {"status": "PASSED", "files": []},
                {"status": "PASSED", "files": []},
                {"status": "PASSED", "files": []},
            ]
        ),
        "fixer": FakeAgent(),
    }

    command = WorkflowRunCommand(
        task_repository=task_repository,
        workflow_repository=workflow_repository,
        constitution_repository=constitution_repository,
        task_parser=task_parser,
        graph_parser=graph_parser,
        researcher_agent=agents["researcher"],
        implementer_agent=agents["implementer"],
        tester_agent=agents["tester"],
        fixer_agent=agents["fixer"],
    )

    result = await command.execute(
        {
            "workflow_id": "workflow-1",
        }
    )

    assert task_repository.requested_ids == [
        "task-2",
        "task-1",
    ]
    assert list(result["results"]) == [
        "task-2",
        "task-1",
    ]


# ---------------------------------------------------------------------------
# Statuses
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_workflow_run_marks_successful_tasks(
    command: WorkflowRunCommand,
) -> None:
    result = await command.execute(
        {
            "workflow_id": "workflow-1",
        }
    )

    assert result["statuses"] == {
        "task-1": TaskStatuses.SUCCESS,
        "task-2": TaskStatuses.SUCCESS,
    }


@pytest.mark.asyncio
async def test_workflow_run_returns_results_for_each_task(
    command: WorkflowRunCommand,
    parsed_task: dict[str, Any],
) -> None:
    result = await command.execute(
        {
            "workflow_id": "workflow-1",
        }
    )

    assert list(result["results"]) == [
        "task-1",
        "task-2",
    ]

    for task_id in ("task-1", "task-2"):
        task_result = result["results"][task_id]

        assert task_result["task_id"] == task_id
        assert task_result["task"] == parsed_task
        assert task_result["constitution"] == "# Constitution"
        assert set(task_result["results"]) == {
            "researcher",
            "implementer",
            "tester",
            "fixer",
        }


# ---------------------------------------------------------------------------
# Agents
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_workflow_run_calls_researcher_for_each_task(
    command: WorkflowRunCommand,
    agents: dict[str, FakeAgent],
) -> None:
    await command.execute(
        {
            "workflow_id": "workflow-1",
        }
    )

    researcher = agents["researcher"]

    assert len(researcher.calls) == 3

    assert [call.get("task_id") for call in researcher.calls] == [
        None,
        "task-1",
        "task-2",
    ]


@pytest.mark.asyncio
async def test_workflow_run_calls_implementer_for_each_participant(
    command: WorkflowRunCommand,
    agents: dict[str, FakeAgent],
) -> None:
    await command.execute(
        {
            "workflow_id": "workflow-1",
        }
    )

    implementer = agents["implementer"]

    assert len(implementer.calls) == 4

    assert [call["participant"]["fqn"] for call in implementer.calls] == [
        "shop.cart.Cart",
        "shop.cart.Item",
        "shop.cart.Cart",
        "shop.cart.Item",
    ]


@pytest.mark.asyncio
async def test_workflow_run_passes_researcher_result_to_implementer(
    command: WorkflowRunCommand,
    agents: dict[str, FakeAgent],
) -> None:
    await command.execute(
        {
            "workflow_id": "workflow-1",
        }
    )

    implementer = agents["implementer"]

    assert implementer.calls[0]["researcher_result"] == {
        "findings": ["Task 1 research"],
    }

    assert implementer.calls[2]["researcher_result"] == {
        "findings": ["Task 2 research"],
    }


@pytest.mark.asyncio
async def test_workflow_run_passes_previous_implementer_results(
    command: WorkflowRunCommand,
    agents: dict[str, FakeAgent],
) -> None:
    await command.execute(
        {
            "workflow_id": "workflow-1",
        }
    )

    implementer = agents["implementer"]

    assert implementer.calls[0]["implementer_results"] == {}

    assert implementer.calls[1]["implementer_results"] == {
        "shop.cart.Cart": {
            "files": ["cart.py"],
        }
    }


@pytest.mark.asyncio
async def test_workflow_run_calls_tester_for_each_gherkin(
    command: WorkflowRunCommand,
    agents: dict[str, FakeAgent],
) -> None:
    await command.execute(
        {
            "workflow_id": "workflow-1",
        }
    )

    tester = agents["tester"]

    assert len(tester.calls) == 4

    assert [call["gherkin"]["given"] for call in tester.calls] == [
        "An empty cart",
        "A cart with an item",
        "An empty cart",
        "A cart with an item",
    ]


@pytest.mark.asyncio
async def test_workflow_run_passes_previous_tester_results(
    command: WorkflowRunCommand,
    agents: dict[str, FakeAgent],
) -> None:
    await command.execute(
        {
            "workflow_id": "workflow-1",
        }
    )

    tester = agents["tester"]

    assert tester.calls[0]["tester_results"] == []

    assert tester.calls[1]["tester_results"] == [
        {
            "status": "PASSED",
            "files": ["test_add.py"],
        }
    ]


# ---------------------------------------------------------------------------
# Fixer
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_workflow_run_calls_fixer_only_for_failed_tests(
    command: WorkflowRunCommand,
    agents: dict[str, FakeAgent],
) -> None:
    await command.execute(
        {
            "workflow_id": "workflow-1",
        }
    )

    assert len(agents["fixer"].calls) == 1


@pytest.mark.asyncio
async def test_workflow_run_passes_failed_test_to_fixer(
    command: WorkflowRunCommand,
    agents: dict[str, FakeAgent],
) -> None:
    await command.execute(
        {
            "workflow_id": "workflow-1",
        }
    )

    context = agents["fixer"].calls[0]

    assert context["task_id"] == "task-1"
    assert context["gherkin"]["given"] == "A cart with an item"
    assert context["tester_result"] == {
        "status": TestResultStatuses.FAILED.value,
        "files": ["test_remove.py"],
    }
    assert context["researcher_result"] == {
        "findings": ["Task 1 research"],
    }


@pytest.mark.asyncio
async def test_workflow_run_does_not_call_fixer_when_tests_pass(
    task_repository: FakeTaskRepository,
    workflow_repository: FakeWorkflowRepository,
    constitution_repository: AsyncMock,
    task_parser: FakeTaskParser,
    graph_parser: FakeGraphParser,
) -> None:
    agents = {
        "researcher": FakeAgent([{}, {}, {}]),
        "implementer": FakeAgent(
            [
                {"files": ["cart.py"]},
                {"files": ["item.py"]},
                {"files": ["cart.py"]},
                {"files": ["item.py"]},
            ]
        ),
        "tester": FakeAgent(
            [
                {"status": "PASSED", "files": []},
                {"status": "PASSED", "files": []},
                {"status": "PASSED", "files": []},
                {"status": "PASSED", "files": []},
            ]
        ),
        "fixer": FakeAgent(),
    }

    command = WorkflowRunCommand(
        task_repository=task_repository,
        workflow_repository=workflow_repository,
        constitution_repository=constitution_repository,
        task_parser=task_parser,
        graph_parser=graph_parser,
        researcher_agent=agents["researcher"],
        implementer_agent=agents["implementer"],
        tester_agent=agents["tester"],
        fixer_agent=agents["fixer"],
    )

    result = await command.execute(
        {
            "workflow_id": "workflow-1",
        }
    )

    assert agents["fixer"].calls == []
    assert result["results"]["task-1"]["results"]["fixer"] == []
    assert result["results"]["task-2"]["results"]["fixer"] == []


# ---------------------------------------------------------------------------
# Workflow execution order
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_workflow_run_executes_agents_in_order(
    command: WorkflowRunCommand,
    agents: dict[str, FakeAgent],
) -> None:
    await command.execute(
        {
            "workflow_id": "workflow-1",
        }
    )

    assert [
        len(agents["researcher"].calls),
        len(agents["implementer"].calls),
        len(agents["tester"].calls),
        len(agents["fixer"].calls),
    ] == [
        3,
        4,
        4,
        1,
    ]


# ---------------------------------------------------------------------------
# Errors and blocked tasks
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_workflow_run_marks_task_error_when_repository_fails(
    tasks: dict[str, dict[str, Any]],
    workflow_repository: FakeWorkflowRepository,
    constitution_repository: AsyncMock,
    task_parser: FakeTaskParser,
    graph_parser: FakeGraphParser,
) -> None:
    task_repository = FailingTaskRepository(
        tasks,
        "Task not found",
    )

    researcher = FakeAgent([{}])

    command = WorkflowRunCommand(
        task_repository=task_repository,
        workflow_repository=workflow_repository,
        constitution_repository=constitution_repository,
        task_parser=task_parser,
        graph_parser=graph_parser,
        researcher_agent=researcher,
        implementer_agent=FakeAgent(),
        tester_agent=FakeAgent(),
        fixer_agent=FakeAgent(),
    )

    with pytest.raises(RuntimeError, match="Task not found"):
        await command.execute(
            {
                "workflow_id": "workflow-1",
            }
        )

    assert task_repository.requested_ids == ["task-1"]

    context = researcher.contexts[0]

    assert context["statuses"]["task-1"] == TaskStatuses.ERROR
    assert context["statuses"]["task-2"] == TaskStatuses.HOLD


@pytest.mark.asyncio
async def test_workflow_run_does_not_execute_dependent_task_after_error(
    tasks: dict[str, dict[str, Any]],
    workflow_repository: FakeWorkflowRepository,
    constitution_repository: AsyncMock,
    task_parser: FakeTaskParser,
    graph_parser: FakeGraphParser,
) -> None:
    task_repository = FailingTaskRepository(
        tasks,
        "Task failed",
    )

    researcher = FakeAgent([{}])

    command = WorkflowRunCommand(
        task_repository=task_repository,
        workflow_repository=workflow_repository,
        constitution_repository=constitution_repository,
        task_parser=task_parser,
        graph_parser=graph_parser,
        researcher_agent=researcher,
        implementer_agent=FakeAgent(),
        tester_agent=FakeAgent(),
        fixer_agent=FakeAgent(),
    )

    with pytest.raises(RuntimeError, match="Task failed"):
        await command.execute(
            {
                "workflow_id": "workflow-1",
            }
        )

    assert task_repository.requested_ids == ["task-1"]

    context = researcher.contexts[0]

    assert context["statuses"]["task-1"] == TaskStatuses.ERROR
    assert context["statuses"]["task-2"] == TaskStatuses.HOLD


@pytest.mark.asyncio
async def test_workflow_run_leaves_cyclic_tasks_on_hold(
    task_repository: FakeTaskRepository,
    workflow_repository: FakeWorkflowRepository,
    constitution_repository: AsyncMock,
    task_parser: FakeTaskParser,
) -> None:
    workflow_repository.workflow["tasks"] = [
        "task-1",
        "task-2",
    ]

    graph_parser = FakeGraphParser(
        {
            "nodes": ["task-1", "task-2"],
            "edges": [
                ("task-1", "task-2"),
                ("task-2", "task-1"),
            ],
        }
    )

    researcher = FakeAgent([{}])

    command = WorkflowRunCommand(
        task_repository=task_repository,
        workflow_repository=workflow_repository,
        constitution_repository=constitution_repository,
        task_parser=task_parser,
        graph_parser=graph_parser,
        researcher_agent=researcher,
        implementer_agent=FakeAgent(),
        tester_agent=FakeAgent(),
        fixer_agent=FakeAgent(),
    )

    result = await command.execute(
        {
            "workflow_id": "workflow-1",
        }
    )

    assert result["statuses"] == {
        "task-1": TaskStatuses.HOLD,
        "task-2": TaskStatuses.HOLD,
    }
    assert result["results"] == {}
    assert task_repository.requested_ids == []
