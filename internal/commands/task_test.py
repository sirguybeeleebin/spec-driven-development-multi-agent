from __future__ import annotations

import asyncio
import json
from pathlib import Path
from unittest.mock import AsyncMock, Mock

from internal.commands.task import (
    CancelTaskCommand,
    ListTasksCommand,
    RunTaskCommand,
)
from internal.models import AgentTestResultStatus, ExecutionStatus


def create_writer() -> Mock:
    writer = Mock()
    writer.write = Mock()
    writer.drain = AsyncMock()
    return writer


def create_agent(result: dict | None = None) -> Mock:
    agent = Mock()
    agent.run = AsyncMock(
        return_value=result
        or {
            "final": {},
            "messages": [],
            "metrics": [],
        }
    )
    return agent


def create_agent_result(
    final: dict | None = None,
    messages: list | None = None,
    metrics: list | None = None,
) -> dict:
    return {
        "final": final or {},
        "messages": messages or [],
        "metrics": metrics or [],
    }


def create_task_inputs(root: Path) -> dict:
    return {
        "root": str(root),
        "constitution": "Project constitution",
        "task": {
            "id": "task-1",
            "goal": "Implement a feature",
        },
        "participants": [
            {
                "type": "target",
                "fqn": "app.services.ExampleService",
                "interface": "class ExampleService: ...",
            },
            {
                "type": "related",
                "fqn": "app.repositories.ExampleRepository",
                "interface": "class ExampleRepository: ...",
            },
        ],
        "sequence": "sequenceDiagram\n    Client->>Service: execute()",
        "gherkin": [
            {
                "name": "Successful execution",
                "fqn": ["app.services.ExampleService"],
                "given": ["the service is initialized"],
                "when": ["the operation is executed"],
                "then": ["the operation succeeds"],
            },
        ],
    }


def test_list_tasks_returns_tasks() -> None:
    async def scenario() -> None:
        tasks = [
            {"id": "task-1", "content": "# Task 1"},
            {"id": "task-2", "content": "# Task 2"},
        ]
        repository = Mock()
        repository.list = AsyncMock(return_value=tasks)
        writer = create_writer()

        command = ListTasksCommand(repository, writer)

        result = await command.execute({})

        assert result == {"tasks": tasks}
        repository.list.assert_awaited_once_with()

        writer.write.assert_called_once_with(
            json.dumps(
                {
                    "type": "result",
                    "data": tasks,
                },
            ).encode()
            + b"\n",
        )
        writer.drain.assert_awaited_once_with()

    asyncio.run(scenario())


def test_list_tasks_returns_empty_list() -> None:
    async def scenario() -> None:
        repository = Mock()
        repository.list = AsyncMock(return_value=[])
        writer = create_writer()

        command = ListTasksCommand(repository, writer)

        result = await command.execute({})

        assert result == {"tasks": []}
        repository.list.assert_awaited_once_with()

        writer.write.assert_called_once_with(
            b'{"type": "result", "data": []}\n',
        )
        writer.drain.assert_awaited_once_with()

    asyncio.run(scenario())


def test_cancel_task_updates_execution_status() -> None:
    async def scenario() -> None:
        execution = {
            "id": "execution-1",
            "status": ExecutionStatus.RUNNING,
            "human_input_request": {
                "message": "Waiting for approval",
            },
        }
        repository = Mock()
        repository.get = AsyncMock(return_value=execution)
        repository.save = AsyncMock()
        writer = create_writer()

        command = CancelTaskCommand(repository, writer)

        result = await command.execute(
            {"execution_id": "execution-1"},
        )

        assert result == {
            "id": "execution-1",
            "status": ExecutionStatus.CANCELLED,
            "human_input_request": None,
        }

        repository.get.assert_awaited_once_with("execution-1")
        repository.save.assert_awaited_once_with(execution)

        writer.write.assert_called_once_with(
            json.dumps(
                {
                    "type": "result",
                    "data": execution,
                },
            ).encode()
            + b"\n",
        )
        writer.drain.assert_awaited_once_with()

    asyncio.run(scenario())


def test_cancel_task_clears_empty_human_input_request() -> None:
    async def scenario() -> None:
        execution = {
            "id": "execution-1",
            "status": ExecutionStatus.RUNNING,
            "human_input_request": None,
        }
        repository = Mock()
        repository.get = AsyncMock(return_value=execution)
        repository.save = AsyncMock()

        command = CancelTaskCommand(repository, create_writer())

        result = await command.execute(
            {"execution_id": "execution-1"},
        )

        assert result["status"] == ExecutionStatus.CANCELLED
        assert result["human_input_request"] is None
        repository.save.assert_awaited_once_with(execution)

    asyncio.run(scenario())


def test_run_task_executes_agents_in_order() -> None:
    async def scenario() -> None:
        researcher = create_agent(
            create_agent_result(
                final={"research": "Research results"},
                messages=["research message"],
                metrics=[{"tokens": 10}],
            ),
        )
        implementer = create_agent(
            create_agent_result(
                final={"target_file": "src/example.py"},
                messages=["implementation message"],
                metrics=[{"tokens": 20}],
            ),
        )
        tester = create_agent(
            create_agent_result(
                final={"status": AgentTestResultStatus.PASSED},
                messages=["test message"],
                metrics=[{"tokens": 30}],
            ),
        )
        fixer = create_agent()

        command = RunTaskCommand(
            researcher,
            implementer,
            tester,
            fixer,
        )

        inputs = create_task_inputs(Path("/project"))

        result = await command.execute(inputs)

        researcher.run.assert_awaited_once_with(
            {
                "task_id": "task-1",
                "goal": "Implement a feature",
                "participants": inputs["participants"],
                "sequence": inputs["sequence"],
            },
        )

        implementer.run.assert_awaited_once_with(
            {
                "goal": "Implement a feature",
                "current_fqn": "app.services.ExampleService",
                "current_interface": "class ExampleService: ...",
                "related_interfaces": [
                    "class ExampleRepository: ...",
                ],
                "sequence": inputs["sequence"],
                "constitution": "Project constitution",
                "researcher_agent_results": {
                    "research": "Research results",
                },
            },
        )

        tester.run.assert_awaited_once_with(
            {
                "current_gherkin": inputs["gherkin"][0],
                "current_interfaces": inputs["participants"],
                "sequence": inputs["sequence"],
            },
        )

        fixer.run.assert_not_awaited()

        assert result == {
            "messages": [
                "research message",
                "implementation message",
                "test message",
            ],
            "metrics": [
                {"tokens": 10},
                {"tokens": 20},
                {"tokens": 30},
            ],
        }

    asyncio.run(scenario())


def test_run_task_skips_implementer_when_there_are_no_targets(
    tmp_path: Path,
) -> None:
    async def scenario() -> None:
        inputs = create_task_inputs(tmp_path)
        inputs["participants"] = [
            {
                "type": "related",
                "fqn": "app.repositories.ExampleRepository",
                "interface": "class ExampleRepository: ...",
            },
        ]
        inputs["gherkin"] = []

        researcher = create_agent(
            create_agent_result(
                final={"research": "Research results"},
                messages=["research message"],
                metrics=[{"tokens": 10}],
            ),
        )
        implementer = create_agent()
        tester = create_agent()
        fixer = create_agent()

        command = RunTaskCommand(
            researcher,
            implementer,
            tester,
            fixer,
        )

        result = await command.execute(inputs)

        researcher.run.assert_awaited_once()
        implementer.run.assert_not_awaited()
        tester.run.assert_not_awaited()
        fixer.run.assert_not_awaited()

        assert result == {
            "messages": ["research message"],
            "metrics": [{"tokens": 10}],
        }

    asyncio.run(scenario())


def test_run_task_executes_implementer_for_each_target(
    tmp_path: Path,
) -> None:
    async def scenario() -> None:
        inputs = create_task_inputs(tmp_path)
        inputs["participants"].append(
            {
                "type": "target",
                "fqn": "app.services.AnotherService",
                "interface": "class AnotherService: ...",
            },
        )
        inputs["gherkin"] = []

        researcher = create_agent(
            create_agent_result(
                final={"research": "Research results"},
            ),
        )
        implementer = create_agent(
            create_agent_result(
                final={"target_file": "src/example.py"},
                messages=["implemented"],
                metrics=[{"tokens": 10}],
            ),
        )
        tester = create_agent()
        fixer = create_agent()

        command = RunTaskCommand(
            researcher,
            implementer,
            tester,
            fixer,
        )

        result = await command.execute(inputs)

        assert implementer.run.await_count == 2
        assert implementer.run.await_args_list[0].args[0]["current_fqn"] == ("app.services.ExampleService")
        assert implementer.run.await_args_list[1].args[0]["current_fqn"] == ("app.services.AnotherService")

        assert result == {
            "messages": ["implemented", "implemented"],
            "metrics": [
                {"tokens": 10},
                {"tokens": 10},
            ],
        }

    asyncio.run(scenario())


def test_run_task_executes_tester_for_each_gherkin(
    tmp_path: Path,
) -> None:
    async def scenario() -> None:
        inputs = create_task_inputs(tmp_path)
        inputs["gherkin"].append(
            {
                "name": "Failed execution",
                "fqn": ["app.services.ExampleService"],
                "given": ["the service is unavailable"],
                "when": ["the operation is executed"],
                "then": ["an error is returned"],
            },
        )

        researcher = create_agent(
            create_agent_result(
                final={"research": "Research results"},
            ),
        )
        implementer = create_agent(
            create_agent_result(
                final={"target_file": "src/example.py"},
            ),
        )
        tester = create_agent(
            create_agent_result(
                final={"status": AgentTestResultStatus.PASSED},
                messages=["test passed"],
                metrics=[{"tokens": 10}],
            ),
        )
        fixer = create_agent()

        command = RunTaskCommand(
            researcher,
            implementer,
            tester,
            fixer,
        )

        result = await command.execute(inputs)

        assert tester.run.await_count == 2
        assert tester.run.await_args_list[0].args[0]["current_gherkin"] == (inputs["gherkin"][0])
        assert tester.run.await_args_list[1].args[0]["current_gherkin"] == (inputs["gherkin"][1])
        fixer.run.assert_not_awaited()

        assert result == {
            "messages": [
                "test passed",
                "test passed",
            ],
            "metrics": [
                {"tokens": 10},
                {"tokens": 10},
            ],
        }

    asyncio.run(scenario())


def test_run_task_does_not_pass_research_results_to_tester(
    tmp_path: Path,
) -> None:
    async def scenario() -> None:
        inputs = create_task_inputs(tmp_path)

        researcher = create_agent(
            create_agent_result(
                final={"research": "Private research results"},
            ),
        )
        implementer = create_agent(
            create_agent_result(
                final={"target_file": "src/example.py"},
            ),
        )
        tester = create_agent(
            create_agent_result(
                final={"status": AgentTestResultStatus.PASSED},
            ),
        )
        fixer = create_agent()

        command = RunTaskCommand(
            researcher,
            implementer,
            tester,
            fixer,
        )

        await command.execute(inputs)

        tester_inputs = tester.run.await_args.args[0]

        assert "researcher_agent_results" not in tester_inputs
        assert "research" not in tester_inputs

    asyncio.run(scenario())


def test_run_task_executes_fixer_when_tester_fails(
    tmp_path: Path,
) -> None:
    async def scenario() -> None:
        implementation_file = tmp_path / "src" / "example.py"
        test_file = tmp_path / "tests" / "test_example.py"

        implementation_file.parent.mkdir(parents=True)
        test_file.parent.mkdir(parents=True)

        implementation_file.write_text(
            "def execute():\n    return None\n",
            encoding="utf-8",
        )
        test_file.write_text(
            "def test_execute():\n    assert execute() == 1\n",
            encoding="utf-8",
        )

        inputs = create_task_inputs(tmp_path)

        researcher = create_agent(
            create_agent_result(
                final={"research": "Research results"},
                messages=["research message"],
                metrics=[{"tokens": 10}],
            ),
        )
        implementer = create_agent(
            create_agent_result(
                final={"target_file": "src/example.py"},
                messages=["implementation message"],
                metrics=[{"tokens": 20}],
            ),
        )
        tester = create_agent(
            create_agent_result(
                final={
                    "status": AgentTestResultStatus.FAILED,
                    "target_file": "tests/test_example.py",
                    "error": "Assertion failed",
                },
                messages=["test failed"],
                metrics=[{"tokens": 30}],
            ),
        )
        fixer = create_agent(
            create_agent_result(
                final={"status": "fixed"},
                messages=["fixer message"],
                metrics=[{"tokens": 40}],
            ),
        )

        command = RunTaskCommand(
            researcher,
            implementer,
            tester,
            fixer,
        )

        result = await command.execute(inputs)

        fixer.run.assert_awaited_once_with(
            {
                "current_implementation_file": str(implementation_file),
                "current_implementation": ("def execute():\n    return None\n"),
                "current_test_file": str(test_file),
                "current_test": ("def test_execute():\n    assert execute() == 1\n"),
                "tester_agent_result": {
                    "status": AgentTestResultStatus.FAILED,
                    "target_file": "tests/test_example.py",
                    "error": "Assertion failed",
                },
            },
        )

        assert result == {
            "messages": [
                "research message",
                "implementation message",
                "test failed",
                "fixer message",
            ],
            "metrics": [
                {"tokens": 10},
                {"tokens": 20},
                {"tokens": 30},
                {"tokens": 40},
            ],
        }

    asyncio.run(scenario())


def test_run_task_does_not_execute_fixer_when_tester_passes(
    tmp_path: Path,
) -> None:
    async def scenario() -> None:
        inputs = create_task_inputs(tmp_path)

        researcher = create_agent()
        implementer = create_agent(
            create_agent_result(
                final={"target_file": "src/example.py"},
            ),
        )
        tester = create_agent(
            create_agent_result(
                final={"status": AgentTestResultStatus.PASSED},
            ),
        )
        fixer = create_agent()

        command = RunTaskCommand(
            researcher,
            implementer,
            tester,
            fixer,
        )

        await command.execute(inputs)

        fixer.run.assert_not_awaited()

    asyncio.run(scenario())


def test_run_task_aggregates_messages_and_metrics_from_all_agents(
    tmp_path: Path,
) -> None:
    async def scenario() -> None:
        inputs = create_task_inputs(tmp_path)
        inputs["gherkin"].append(
            {
                "name": "Another scenario",
                "fqn": ["app.services.ExampleService"],
                "given": [],
                "when": [],
                "then": [],
            },
        )

        researcher = create_agent(
            create_agent_result(
                final={},
                messages=["research"],
                metrics=[{"agent": "researcher"}],
            ),
        )
        implementer = create_agent(
            create_agent_result(
                final={"target_file": "src/example.py"},
                messages=["implement"],
                metrics=[{"agent": "implementer"}],
            ),
        )
        tester = create_agent(
            create_agent_result(
                final={"status": AgentTestResultStatus.PASSED},
                messages=["test"],
                metrics=[{"agent": "tester"}],
            ),
        )
        fixer = create_agent()

        command = RunTaskCommand(
            researcher,
            implementer,
            tester,
            fixer,
        )

        result = await command.execute(inputs)

        assert result["messages"] == [
            "research",
            "implement",
            "test",
            "test",
        ]
        assert result["metrics"] == [
            {"agent": "researcher"},
            {"agent": "implementer"},
            {"agent": "tester"},
            {"agent": "tester"},
        ]

    asyncio.run(scenario())
