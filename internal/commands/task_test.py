from __future__ import annotations

from copy import deepcopy
from unittest.mock import AsyncMock

import pytest

from internal.commands.task import (
    TaskCancelCommand,
    TaskListCommand,
    TaskRunCommand,
)
from internal.models import ExecutionStatuses, TestResultStatuses


@pytest.fixture
def repository() -> AsyncMock:
    repository = AsyncMock()
    repository.get.return_value = {
        "id": "task-1",
        "status": ExecutionStatuses.RUNNING,
    }
    repository.list.return_value = [
        {"id": "task-1"},
        {"id": "task-2"},
    ]
    return repository


@pytest.mark.asyncio
async def test_task_cancel(repository: AsyncMock) -> None:
    command = TaskCancelCommand(repository)

    result = await command.execute({"task_id": "task-1"})

    expected_task = {
        "id": "task-1",
        "status": ExecutionStatuses.CANCELLED,
    }

    assert result == {
        "task_id": "task-1",
        "status": ExecutionStatuses.CANCELLED,
    }
    repository.get.assert_awaited_once_with("task-1")
    repository.save.assert_awaited_once_with("task-1", expected_task)


@pytest.mark.asyncio
async def test_task_list(repository: AsyncMock) -> None:
    command = TaskListCommand(repository)

    result = await command.execute({})

    assert result == {
        "tasks": [
            {"id": "task-1"},
            {"id": "task-2"},
        ],
    }
    repository.list.assert_awaited_once_with()
    repository.get.assert_not_awaited()
    repository.save.assert_not_awaited()


@pytest.mark.asyncio
async def test_task_run_accumulates_all_agent_results_in_shared_context() -> None:
    researcher_agent = AsyncMock()
    implementer_agent = AsyncMock()
    tester_agent = AsyncMock()
    fixer_agent = AsyncMock()

    researcher_result = {
        "final": {
            "summary": "Research completed",
        },
    }

    implementer_results = {
        "ParticipantA": {
            "final": {
                "files": [
                    {"path": "participant_a.py", "content": "class ParticipantA: pass"},
                ],
            },
        },
        "ParticipantB": {
            "final": {
                "files": [
                    {"path": "participant_b.py", "content": "class ParticipantB: pass"},
                ],
            },
        },
    }

    tester_results = [
        {
            "final": {
                "status": TestResultStatuses.PASSED,
                "files": [],
            },
        },
        {
            "final": {
                "status": TestResultStatuses.FAILED,
                "files": [
                    {"path": "test_participants.py", "content": "def test_participants(): pass"},
                ],
            },
        },
    ]

    fixer_results = [
        {"final": {"summary": "ParticipantA fixed"}},
        {"final": {"summary": "ParticipantB fixed"}},
    ]

    researcher_agent.run.return_value = researcher_result
    implementer_agent.run.side_effect = [
        implementer_results["ParticipantA"],
        implementer_results["ParticipantB"],
    ]
    tester_agent.run.side_effect = tester_results
    fixer_agent.run.side_effect = fixer_results

    agent_contexts: dict[str, list[dict]] = {
        "researcher": [],
        "implementer": [],
        "tester": [],
        "fixer": [],
    }
    context_ids: list[int] = []

    async def capture_researcher(context: dict) -> dict:
        agent_contexts["researcher"].append(deepcopy(context))
        context_ids.append(id(context))
        return researcher_result

    async def capture_implementer(context: dict) -> dict:
        agent_contexts["implementer"].append(deepcopy(context))
        context_ids.append(id(context))

        participant = context["current_participant"]
        return implementer_results[participant["fqn"]]

    async def capture_tester(context: dict) -> dict:
        agent_contexts["tester"].append(deepcopy(context))
        context_ids.append(id(context))

        gherkin = context["current_gherkin"]
        if gherkin["id"] == "gherkin-1":
            return tester_results[0]

        return tester_results[1]

    async def capture_fixer(context: dict) -> dict:
        agent_contexts["fixer"].append(deepcopy(context))
        context_ids.append(id(context))

        return fixer_results[len(agent_contexts["fixer"]) - 1]

    researcher_agent.run.side_effect = capture_researcher
    implementer_agent.run.side_effect = capture_implementer
    tester_agent.run.side_effect = capture_tester
    fixer_agent.run.side_effect = capture_fixer

    args = {
        "task": {
            "id": "task-1",
            "goal": "Implement participants",
            "participants": [
                {"fqn": "ParticipantA"},
                {"fqn": "ParticipantB"},
            ],
            "gherkins": [
                {
                    "id": "gherkin-1",
                    "fqns": ["ParticipantA"],
                },
                {
                    "id": "gherkin-2",
                    "fqns": ["ParticipantA", "ParticipantB"],
                },
            ],
        },
        "root": "/project",
    }

    command = TaskRunCommand(
        researcher_agent=researcher_agent,
        implementer_agent=implementer_agent,
        tester_agent=tester_agent,
        fixer_agent=fixer_agent,
    )

    result = await command.execute(args)

    # All agents receive the same context object.
    assert len(set(context_ids)) == 1

    # The input arguments are not mutated.
    assert "researcher_agent_results" not in args
    assert "implementer_agent_results" not in args
    assert "tester_agent_results" not in args

    # Researcher receives the initial context.
    assert agent_contexts["researcher"] == [
        {
            "task": args["task"],
            "root": "/project",
        },
    ]

    # Implementers receive the researcher result and share context.
    assert len(agent_contexts["implementer"]) == 2

    assert agent_contexts["implementer"][0]["researcher_agent_results"] == (researcher_result)
    assert agent_contexts["implementer"][0]["current_participant"] == {
        "fqn": "ParticipantA",
    }

    assert agent_contexts["implementer"][1]["implementer_agent_results"] == {
        "ParticipantA": implementer_results["ParticipantA"],
    }
    assert agent_contexts["implementer"][1]["current_participant"] == {
        "fqn": "ParticipantB",
    }

    # Testers receive all implementer results.
    assert len(agent_contexts["tester"]) == 2

    for context in agent_contexts["tester"]:
        assert context["researcher_agent_results"] == researcher_result
        assert context["implementer_agent_results"] == implementer_results

    assert agent_contexts["tester"][0]["current_gherkin"]["id"] == "gherkin-1"
    assert agent_contexts["tester"][1]["current_gherkin"]["id"] == "gherkin-2"

    # The fixer runs once for each FQN in the failed Gherkin.
    assert len(agent_contexts["fixer"]) == 2

    fixer_context_a = agent_contexts["fixer"][0]
    assert fixer_context_a["current_fqn"] == "ParticipantA"
    assert fixer_context_a["implementation_files"] == (implementer_results["ParticipantA"]["final"]["files"])
    assert fixer_context_a["test_files"] == tester_results[1]["final"]["files"]

    fixer_context_b = agent_contexts["fixer"][1]
    assert fixer_context_b["current_fqn"] == "ParticipantB"
    assert fixer_context_b["implementation_files"] == (implementer_results["ParticipantB"]["final"]["files"])
    assert fixer_context_b["test_files"] == tester_results[1]["final"]["files"]

    # The final context contains every agent result.
    assert result["researcher_agent_results"] == researcher_result
    assert result["implementer_agent_results"] == implementer_results
    assert result["tester_agent_results"] == tester_results
    assert result["fixer_agent_results"] == fixer_results

    # The final context retains the last processing values.
    assert result["current_participant"] == {"fqn": "ParticipantB"}
    assert result["current_gherkin"]["id"] == "gherkin-2"
    assert result["current_fqn"] == "ParticipantB"

    researcher_agent.run.assert_awaited_once()
    assert implementer_agent.run.await_count == 2
    assert tester_agent.run.await_count == 2
    assert fixer_agent.run.await_count == 2


@pytest.mark.asyncio
async def test_task_run_does_not_call_fixer_when_all_tests_pass() -> None:
    researcher_agent = AsyncMock()
    implementer_agent = AsyncMock()
    tester_agent = AsyncMock()
    fixer_agent = AsyncMock()

    researcher_agent.run.return_value = {"final": {"summary": "Research"}}
    implementer_agent.run.return_value = {
        "final": {
            "files": [],
        },
    }
    tester_agent.run.return_value = {
        "final": {
            "status": TestResultStatuses.PASSED,
            "files": [],
        },
    }

    args = {
        "task": {
            "participants": [
                {"fqn": "ParticipantA"},
            ],
            "gherkins": [
                {
                    "id": "gherkin-1",
                    "fqns": ["ParticipantA"],
                },
            ],
        },
    }

    command = TaskRunCommand(
        researcher_agent=researcher_agent,
        implementer_agent=implementer_agent,
        tester_agent=tester_agent,
        fixer_agent=fixer_agent,
    )

    result = await command.execute(args)

    fixer_agent.run.assert_not_awaited()
    assert "fixer_agent_results" not in result
    assert len(result["tester_agent_results"]) == 1


@pytest.mark.asyncio
async def test_task_run_with_no_participants_and_no_gherkins() -> None:
    researcher_agent = AsyncMock()
    implementer_agent = AsyncMock()
    tester_agent = AsyncMock()
    fixer_agent = AsyncMock()

    researcher_agent.run.return_value = {
        "final": {
            "summary": "Research completed",
        },
    }

    args = {
        "task": {
            "participants": [],
            "gherkins": [],
        },
    }

    command = TaskRunCommand(
        researcher_agent=researcher_agent,
        implementer_agent=implementer_agent,
        tester_agent=tester_agent,
        fixer_agent=fixer_agent,
    )

    result = await command.execute(args)

    researcher_agent.run.assert_awaited_once()
    implementer_agent.run.assert_not_awaited()
    tester_agent.run.assert_not_awaited()
    fixer_agent.run.assert_not_awaited()

    assert result["researcher_agent_results"] == {
        "final": {
            "summary": "Research completed",
        },
    }
    assert result["implementer_agent_results"] == {}
    assert result["tester_agent_results"] == []
    assert "fixer_agent_results" not in result
