from __future__ import annotations

from copy import deepcopy
from unittest.mock import AsyncMock

import pytest

from internal.commands.workflow import (
    WorkflowCancelCommand,
    WorkflowListCommand,
    WorkflowRunCommand,
)
from internal.models import ExecutionStatuses, TaskStatuses, TestResultStatuses


@pytest.fixture
def repository() -> AsyncMock:
    repository = AsyncMock()
    repository.get.return_value = {
        "id": "workflow-1",
        "status": ExecutionStatuses.RUNNING,
    }
    repository.list.return_value = [
        {"id": "workflow-1"},
        {"id": "workflow-2"},
    ]
    return repository


@pytest.mark.asyncio
async def test_workflow_cancel(repository: AsyncMock) -> None:
    command = WorkflowCancelCommand(repository)

    result = await command.execute({"workflow_id": "workflow-1"})

    expected_workflow = {
        "id": "workflow-1",
        "status": ExecutionStatuses.CANCELLED,
    }

    assert result == {
        "workflow_id": "workflow-1",
        "status": ExecutionStatuses.CANCELLED,
    }
    repository.get.assert_awaited_once_with("workflow-1")
    repository.save.assert_awaited_once_with("workflow-1", expected_workflow)


@pytest.mark.asyncio
async def test_workflow_list(repository: AsyncMock) -> None:
    command = WorkflowListCommand(repository)

    result = await command.execute({})

    assert result == {
        "workflows": [
            {"id": "workflow-1"},
            {"id": "workflow-2"},
        ],
    }
    repository.list.assert_awaited_once_with()
    repository.get.assert_not_awaited()
    repository.save.assert_not_awaited()


@pytest.mark.asyncio
async def test_workflow_run_executes_tasks_in_dependency_order() -> None:
    researcher_agent = AsyncMock()
    implementer_agent = AsyncMock()
    tester_agent = AsyncMock()
    fixer_agent = AsyncMock()

    researcher_results = {
        "task-a": {"final": {"summary": "Research A"}},
        "task-b": {"final": {"summary": "Research B"}},
    }

    implementation_results = {
        "task-a": {
            "ParticipantA": {
                "final": {
                    "files": [
                        {
                            "path": "participant_a.py",
                            "content": "class ParticipantA: pass",
                        },
                    ],
                },
            },
        },
        "task-b": {
            "ParticipantB": {
                "final": {
                    "files": [
                        {
                            "path": "participant_b.py",
                            "content": "class ParticipantB: pass",
                        },
                    ],
                },
            },
        },
    }

    tester_results = {
        "task-a": {
            "final": {
                "status": TestResultStatuses.PASSED,
                "files": [],
            },
        },
        "task-b": {
            "final": {
                "status": TestResultStatuses.FAILED,
                "files": [
                    {
                        "path": "test_b.py",
                        "content": "def test_b(): pass",
                    },
                ],
            },
        },
    }

    fixer_result = {
        "final": {
            "summary": "ParticipantB fixed",
        },
    }

    context_ids: list[int] = []
    researcher_contexts: list[dict] = []
    implementer_contexts: list[dict] = []
    tester_contexts: list[dict] = []
    fixer_contexts: list[dict] = []

    async def run_researcher(context: dict) -> dict:
        context_ids.append(id(context))
        researcher_contexts.append(deepcopy(context))
        return researcher_results[context["current_task_id"]]

    async def run_implementer(context: dict) -> dict:
        context_ids.append(id(context))
        implementer_contexts.append(deepcopy(context))

        task_id = context["current_task_id"]
        fqn = context["current_participant"]["fqn"]

        return implementation_results[task_id][fqn]

    async def run_tester(context: dict) -> dict:
        context_ids.append(id(context))
        tester_contexts.append(deepcopy(context))
        return tester_results[context["current_task_id"]]

    async def run_fixer(context: dict) -> dict:
        context_ids.append(id(context))
        fixer_contexts.append(deepcopy(context))
        return fixer_result

    researcher_agent.run.side_effect = run_researcher
    implementer_agent.run.side_effect = run_implementer
    tester_agent.run.side_effect = run_tester
    fixer_agent.run.side_effect = run_fixer

    args = {
        "tasks": {
            "task-a": {
                "participants": [
                    {"fqn": "ParticipantA"},
                ],
                "gherkins": [
                    {
                        "id": "gherkin-a",
                        "fqns": ["ParticipantA"],
                    },
                ],
            },
            "task-b": {
                "participants": [
                    {"fqn": "ParticipantB"},
                ],
                "gherkins": [
                    {
                        "id": "gherkin-b",
                        "fqns": ["ParticipantB"],
                    },
                ],
            },
        },
        "graph": {
            "edges": [
                {
                    "source": "task-a",
                    "target": "task-b",
                },
            ],
        },
        "root": "/project",
    }

    command = WorkflowRunCommand(
        researcher_agent=researcher_agent,
        implementer_agent=implementer_agent,
        tester_agent=tester_agent,
        fixer_agent=fixer_agent,
    )

    result = await command.execute(args)

    # All agents receive the same shared context object.
    assert len(set(context_ids)) == 1

    # The original arguments are not mutated.
    assert "statuses" not in args
    assert "task_results" not in args

    # Both tasks have completed successfully.
    assert result["statuses"] == {
        "task-a": TaskStatuses.SUCCESS,
        "task-b": TaskStatuses.SUCCESS,
    }

    assert result["task_results"] == {
        "task-a": {
            "researcher_agent_results": researcher_results["task-a"],
            "implementer_agent_results": implementation_results["task-a"],
            "tester_agent_results": [tester_results["task-a"]],
            "fixer_agent_results": [],
            "status": TaskStatuses.SUCCESS,
        },
        "task-b": {
            "researcher_agent_results": researcher_results["task-b"],
            "implementer_agent_results": implementation_results["task-b"],
            "tester_agent_results": [tester_results["task-b"]],
            "fixer_agent_results": [fixer_result],
            "status": TaskStatuses.SUCCESS,
        },
    }

    # The dependent task starts only after its dependency has succeeded.
    task_a_research_index = next(
        i for i, context in enumerate(researcher_contexts) if context["current_task_id"] == "task-a"
    )
    task_b_research_index = next(
        i for i, context in enumerate(researcher_contexts) if context["current_task_id"] == "task-b"
    )
    assert task_a_research_index < task_b_research_index

    # The second task sees the first task's stored results.
    task_b_context = researcher_contexts[task_b_research_index]
    assert task_b_context["task_results"]["task-a"]["status"] == TaskStatuses.SUCCESS
    assert task_b_context["task_results"]["task-a"]["researcher_agent_results"] == researcher_results["task-a"]

    # Implementer receives the current task and participant.
    assert len(implementer_contexts) == 2

    for context in implementer_contexts:
        task_id = context["current_task_id"]
        assert context["current_participant"]["fqn"] == ("ParticipantA" if task_id == "task-a" else "ParticipantB")
        assert context["researcher_agent_results"] == researcher_results[task_id]

    # Tester receives the implementation results for its current task.
    assert len(tester_contexts) == 2

    for context in tester_contexts:
        task_id = context["current_task_id"]
        assert context["implementer_agent_results"] == implementation_results[task_id]

    # Fixer runs for the failed Gherkin and receives its relevant files.
    assert len(fixer_contexts) == 1

    fixer_context = fixer_contexts[0]
    assert fixer_context["current_task_id"] == "task-b"
    assert fixer_context["current_fqn"] == "ParticipantB"
    assert fixer_context["implementation_files"] == (implementation_results["task-b"]["ParticipantB"]["final"]["files"])
    assert fixer_context["test_files"] == tester_results["task-b"]["final"]["files"]
    assert fixer_context["tester_agent_result"] == tester_results["task-b"]

    # The final top-level fields refer to the last executed task.
    assert result["current_task_id"] == "task-b"
    assert result["current_task"] == args["tasks"]["task-b"]
    assert result["researcher_agent_results"] == researcher_results["task-b"]
    assert result["implementer_agent_results"] == implementation_results["task-b"]
    assert result["tester_agent_results"] == [tester_results["task-b"]]
    assert result["fixer_agent_results"] == [fixer_result]

    assert researcher_agent.run.await_count == 2
    assert implementer_agent.run.await_count == 2
    assert tester_agent.run.await_count == 2
    assert fixer_agent.run.await_count == 1


@pytest.mark.asyncio
async def test_workflow_run_blocks_dependent_tasks_after_error() -> None:
    researcher_agent = AsyncMock()
    implementer_agent = AsyncMock()
    tester_agent = AsyncMock()
    fixer_agent = AsyncMock()

    researcher_contexts: list[dict] = []

    async def run_researcher(context: dict) -> dict:
        researcher_contexts.append(deepcopy(context))

        if context["current_task_id"] == "task-a":
            raise RuntimeError("Research failed")

        return {
            "final": {
                "summary": "Research completed",
            },
        }

    researcher_agent.run.side_effect = run_researcher
    implementer_agent.run.return_value = {"final": {"files": []}}
    tester_agent.run.return_value = {
        "final": {
            "status": TestResultStatuses.PASSED,
            "files": [],
        },
    }

    args = {
        "tasks": {
            "task-a": {
                "participants": [],
                "gherkins": [],
            },
            "task-b": {
                "participants": [],
                "gherkins": [],
            },
            "task-c": {
                "participants": [],
                "gherkins": [],
            },
        },
        "graph": {
            "edges": [
                {
                    "source": "task-a",
                    "target": "task-b",
                },
            ],
        },
    }

    command = WorkflowRunCommand(
        researcher_agent=researcher_agent,
        implementer_agent=implementer_agent,
        tester_agent=tester_agent,
        fixer_agent=fixer_agent,
    )

    result = await command.execute(args)

    assert result["statuses"] == {
        "task-a": TaskStatuses.ERROR,
        "task-b": TaskStatuses.HOLD,
        "task-c": TaskStatuses.SUCCESS,
    }

    assert result["task_results"]["task-a"] == {
        "researcher_agent_results": None,
        "implementer_agent_results": {},
        "tester_agent_results": [],
        "fixer_agent_results": [],
        "status": TaskStatuses.ERROR,
        "error": "Research failed",
    }

    # Blocked tasks are not started, so no task_results entry is created.
    assert "task-b" not in result["task_results"]

    assert result["task_results"]["task-c"]["status"] == TaskStatuses.SUCCESS

    # The dependent task is never executed.
    executed_task_ids = {context["current_task_id"] for context in researcher_contexts}
    assert executed_task_ids == {"task-a", "task-c"}

    assert researcher_agent.run.await_count == 2
    assert implementer_agent.run.await_count == 0
    assert tester_agent.run.await_count == 0
    fixer_agent.run.assert_not_awaited()


@pytest.mark.asyncio
async def test_workflow_run_with_empty_tasks() -> None:
    researcher_agent = AsyncMock()
    implementer_agent = AsyncMock()
    tester_agent = AsyncMock()
    fixer_agent = AsyncMock()

    command = WorkflowRunCommand(
        researcher_agent=researcher_agent,
        implementer_agent=implementer_agent,
        tester_agent=tester_agent,
        fixer_agent=fixer_agent,
    )

    result = await command.execute(
        {
            "tasks": {},
            "graph": {
                "edges": [],
            },
        }
    )

    assert result["statuses"] == {}
    assert result["task_results"] == {}

    researcher_agent.run.assert_not_awaited()
    implementer_agent.run.assert_not_awaited()
    tester_agent.run.assert_not_awaited()
    fixer_agent.run.assert_not_awaited()


@pytest.mark.asyncio
async def test_workflow_run_with_no_dependencies() -> None:
    researcher_agent = AsyncMock()
    implementer_agent = AsyncMock()
    tester_agent = AsyncMock()
    fixer_agent = AsyncMock()

    researcher_agent.run.return_value = {
        "final": {
            "summary": "Research completed",
        },
    }

    command = WorkflowRunCommand(
        researcher_agent=researcher_agent,
        implementer_agent=implementer_agent,
        tester_agent=tester_agent,
        fixer_agent=fixer_agent,
    )

    result = await command.execute(
        {
            "tasks": {
                "task-a": {
                    "participants": [],
                    "gherkins": [],
                },
                "task-b": {
                    "participants": [],
                    "gherkins": [],
                },
            },
            "graph": {
                "edges": [],
            },
        }
    )

    assert result["statuses"] == {
        "task-a": TaskStatuses.SUCCESS,
        "task-b": TaskStatuses.SUCCESS,
    }

    assert set(result["task_results"]) == {"task-a", "task-b"}
    assert researcher_agent.run.await_count == 2
