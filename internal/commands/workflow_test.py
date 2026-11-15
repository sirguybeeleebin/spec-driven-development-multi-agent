from __future__ import annotations

import asyncio
from pathlib import Path
from unittest.mock import AsyncMock, Mock

from internal.commands.workflow import (
    CancelWorkflowCommand,
    ListWorkflowsCommand,
    RunWorkflowCommand,
)
from internal.models import AgentTestResultStatus, ExecutionStatus, TaskStatus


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
        },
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


def create_task(
    task_id: str,
    *,
    participants: list | None = None,
    gherkin: list | None = None,
) -> dict:
    return {
        "id": task_id,
        "goal": f"Implement {task_id}",
        "participants": participants
        if participants is not None
        else [
            {
                "type": "target",
                "fqn": f"app.services.{task_id.title()}Service",
                "interface": f"class {task_id.title()}Service: ...",
            },
            {
                "type": "related",
                "fqn": "app.repositories.ExampleRepository",
                "interface": "class ExampleRepository: ...",
            },
        ],
        "sequence": "sequenceDiagram\n    Client->>Service: execute()",
        "gherkin": gherkin
        if gherkin is not None
        else [
            {
                "name": "Successful execution",
                "fqn": [f"app.services.{task_id.title()}Service"],
                "given": ["the service is initialized"],
                "when": ["the operation is executed"],
                "then": ["the operation succeeds"],
            },
        ],
    }


def create_inputs(
    root: Path,
    tasks: dict | None = None,
    nodes: list | None = None,
    edges: list | None = None,
) -> dict:
    tasks = (
        tasks
        if tasks is not None
        else {
            "task-1": create_task("task-1"),
        }
    )
    nodes = nodes if nodes is not None else list(tasks)

    return {
        "root": str(root),
        "constitution": "Project constitution",
        "tasks": tasks,
        "graph": {
            "nodes": nodes,
            "edges": edges if edges is not None else [],
        },
    }


def create_command(
    researcher: Mock | None = None,
    implementer: Mock | None = None,
    tester: Mock | None = None,
    fixer: Mock | None = None,
) -> RunWorkflowCommand:
    return RunWorkflowCommand(
        researcher or create_agent(),
        implementer
        or create_agent(
            create_agent_result(
                final={"target_file": "src/example.py"},
            ),
        ),
        tester
        or create_agent(
            create_agent_result(
                final={"status": AgentTestResultStatus.PASSED},
            ),
        ),
        fixer or create_agent(),
    )


def test_list_workflows_returns_workflows() -> None:
    async def scenario() -> None:
        workflows = [
            {"id": "workflow-1", "content": "# Workflow 1"},
            {"id": "workflow-2", "content": "# Workflow 2"},
        ]
        repository = Mock()
        repository.list = AsyncMock(return_value=workflows)
        writer = create_writer()

        command = ListWorkflowsCommand(repository, writer)

        result = await command.execute({})

        assert result == {"workflows": workflows}
        repository.list.assert_awaited_once_with()

        writer.write.assert_called_once_with(
            (
                b'{"type": "result", "data": '
                b'[{"id": "workflow-1", "content": "# Workflow 1"}, '
                b'{"id": "workflow-2", "content": "# Workflow 2"}]}\n'
            ),
        )
        writer.drain.assert_awaited_once_with()

    asyncio.run(scenario())


def test_list_workflows_returns_empty_list() -> None:
    async def scenario() -> None:
        repository = Mock()
        repository.list = AsyncMock(return_value=[])
        writer = create_writer()

        command = ListWorkflowsCommand(repository, writer)

        result = await command.execute({})

        assert result == {"workflows": []}
        repository.list.assert_awaited_once_with()
        writer.write.assert_called_once_with(
            b'{"type": "result", "data": []}\n',
        )
        writer.drain.assert_awaited_once_with()

    asyncio.run(scenario())


def test_cancel_workflow_updates_execution_status() -> None:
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

        command = CancelWorkflowCommand(repository, writer)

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

        writer.write.assert_called_once()
        assert writer.write.call_args.args[0].endswith(b"\n")
        writer.drain.assert_awaited_once_with()

    asyncio.run(scenario())


def test_cancel_workflow_clears_human_input_request() -> None:
    async def scenario() -> None:
        execution = {
            "id": "execution-1",
            "status": ExecutionStatus.RUNNING,
            "human_input_request": None,
        }
        repository = Mock()
        repository.get = AsyncMock(return_value=execution)
        repository.save = AsyncMock()

        command = CancelWorkflowCommand(repository, create_writer())

        result = await command.execute(
            {"execution_id": "execution-1"},
        )

        assert result["status"] == ExecutionStatus.CANCELLED
        assert result["human_input_request"] is None
        repository.save.assert_awaited_once_with(execution)

    asyncio.run(scenario())


def test_run_workflow_executes_single_task(tmp_path: Path) -> None:
    async def scenario() -> None:
        task = create_task("task-1")
        inputs = create_inputs(tmp_path, {"task-1": task})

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

        command = create_command(
            researcher,
            implementer,
            tester,
            fixer,
        )

        result = await command.execute(inputs)

        assert result["status"] == {"task-1": TaskStatus.SUCCESS}
        assert result["messages"] == [
            "research message",
            "implementation message",
            "test message",
        ]

        assert result["metrics"][:3] == [
            {"tokens": 10},
            {"tokens": 20},
            {"tokens": 30},
        ]
        assert result["metrics"][3]["name"] == "task_duration"
        assert result["metrics"][3]["value"] >= 0
        assert result["metrics"][4]["name"] == "workflow_duration"
        assert result["metrics"][4]["value"] >= 0

        researcher.run.assert_awaited_once_with(
            {
                "task_id": "task-1",
                "goal": task["goal"],
                "participants": task["participants"],
                "sequence": task["sequence"],
            },
        )

        implementer.run.assert_awaited_once_with(
            {
                "goal": task["goal"],
                "current_fqn": "app.services.Task-1Service",
                "current_interface": "class Task-1Service: ...",
                "related_interfaces": [
                    "class ExampleRepository: ...",
                ],
                "sequence": task["sequence"],
                "constitution": "Project constitution",
                "researcher_agent_results": {
                    "research": "Research results",
                },
            },
        )

        tester.run.assert_awaited_once_with(
            {
                "current_gherkin": task["gherkin"][0],
                "current_interfaces": task["participants"],
                "sequence": task["sequence"],
            },
        )
        fixer.run.assert_not_awaited()

    asyncio.run(scenario())


def test_run_workflow_executes_independent_tasks(tmp_path: Path) -> None:
    async def scenario() -> None:
        tasks = {
            "task-1": create_task("task-1"),
            "task-2": create_task("task-2"),
        }
        inputs = create_inputs(
            tmp_path,
            tasks,
            nodes=["task-1", "task-2"],
        )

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

        command = create_command(
            researcher,
            implementer,
            tester,
            fixer,
        )

        result = await command.execute(inputs)

        assert result["status"] == {
            "task-1": TaskStatus.SUCCESS,
            "task-2": TaskStatus.SUCCESS,
        }
        assert researcher.run.await_count == 2
        assert implementer.run.await_count == 2
        assert tester.run.await_count == 2
        fixer.run.assert_not_awaited()

    asyncio.run(scenario())


def test_run_workflow_executes_tasks_in_dependency_order(
    tmp_path: Path,
) -> None:
    async def scenario() -> None:
        tasks = {
            "task-1": create_task("task-1"),
            "task-2": create_task("task-2"),
            "task-3": create_task("task-3"),
        }
        inputs = create_inputs(
            tmp_path,
            tasks,
            nodes=["task-1", "task-2", "task-3"],
            edges=[
                ("task-1", "task-2"),
                ("task-2", "task-3"),
            ],
        )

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

        command = create_command(
            researcher,
            implementer,
            tester,
        )

        result = await command.execute(inputs)

        assert result["status"] == {
            "task-1": TaskStatus.SUCCESS,
            "task-2": TaskStatus.SUCCESS,
            "task-3": TaskStatus.SUCCESS,
        }

        researcher_task_ids = [item.args[0]["task_id"] for item in researcher.run.await_args_list]
        assert researcher_task_ids == [
            "task-1",
            "task-2",
            "task-3",
        ]

    asyncio.run(scenario())


def test_run_workflow_holds_dependent_tasks_when_dependency_fails(
    tmp_path: Path,
) -> None:
    async def scenario() -> None:
        tasks = {
            "task-1": create_task("task-1"),
            "task-2": create_task("task-2"),
            "task-3": create_task("task-3"),
        }
        inputs = create_inputs(
            tmp_path,
            tasks,
            nodes=["task-1", "task-2", "task-3"],
            edges=[
                ("task-1", "task-2"),
                ("task-2", "task-3"),
            ],
        )

        researcher = create_agent()
        researcher.run.side_effect = [
            RuntimeError("Research failed"),
            create_agent_result(),
        ]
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

        command = create_command(
            researcher,
            implementer,
            tester,
        )

        result = await command.execute(inputs)

        assert result["status"] == {
            "task-1": TaskStatus.ERROR,
            "task-2": TaskStatus.HOLD,
            "task-3": TaskStatus.HOLD,
        }

        assert researcher.run.await_count == 1
        implementer.run.assert_not_awaited()
        tester.run.assert_not_awaited()

        assert result["messages"] == [
            {
                "role": "system",
                "content": ("Task task-1 failed: RuntimeError: Research failed"),
            },
        ]

    asyncio.run(scenario())


def test_run_workflow_continues_independent_tasks_after_failure(
    tmp_path: Path,
) -> None:
    async def scenario() -> None:
        tasks = {
            "task-1": create_task("task-1"),
            "task-2": create_task("task-2"),
            "task-3": create_task("task-3"),
        }
        inputs = create_inputs(
            tmp_path,
            tasks,
            nodes=["task-1", "task-2", "task-3"],
            edges=[("task-1", "task-2")],
        )

        researcher = create_agent()
        researcher.run.side_effect = [
            RuntimeError("Research failed"),
            create_agent_result(),
        ]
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

        command = create_command(
            researcher,
            implementer,
            tester,
        )

        result = await command.execute(inputs)

        assert result["status"] == {
            "task-1": TaskStatus.ERROR,
            "task-2": TaskStatus.HOLD,
            "task-3": TaskStatus.SUCCESS,
        }

        assert researcher.run.await_count == 2
        assert implementer.run.await_count == 1
        assert tester.run.await_count == 1

    asyncio.run(scenario())


def test_run_workflow_detects_cycle(tmp_path: Path) -> None:
    async def scenario() -> None:
        tasks = {
            "task-1": create_task("task-1"),
            "task-2": create_task("task-2"),
        }
        inputs = create_inputs(
            tmp_path,
            tasks,
            nodes=["task-1", "task-2"],
            edges=[
                ("task-1", "task-2"),
                ("task-2", "task-1"),
            ],
        )

        researcher = create_agent()
        implementer = create_agent()
        tester = create_agent()
        fixer = create_agent()

        command = create_command(
            researcher,
            implementer,
            tester,
            fixer,
        )

        try:
            await command.execute(inputs)
        except ValueError as error:
            assert str(error) == "Workflow graph contains a cycle"
        else:
            raise AssertionError("Expected a cycle error")

        researcher.run.assert_not_awaited()
        implementer.run.assert_not_awaited()
        tester.run.assert_not_awaited()
        fixer.run.assert_not_awaited()

    asyncio.run(scenario())


def test_run_workflow_rejects_unknown_edge_node(
    tmp_path: Path,
) -> None:
    async def scenario() -> None:
        tasks = {
            "task-1": create_task("task-1"),
        }
        inputs = create_inputs(
            tmp_path,
            tasks,
            nodes=["task-1"],
            edges=[("task-1", "task-2")],
        )

        command = create_command()

        try:
            await command.execute(inputs)
        except ValueError as error:
            assert str(error) == ("Graph edge references an unknown task: task-1 -> task-2")
        else:
            raise AssertionError("Expected an unknown task error")

    asyncio.run(scenario())


def test_run_workflow_rejects_tasks_missing_from_graph(
    tmp_path: Path,
) -> None:
    async def scenario() -> None:
        tasks = {
            "task-1": create_task("task-1"),
        }
        inputs = create_inputs(
            tmp_path,
            tasks,
            nodes=["task-1", "task-2"],
        )

        command = create_command()

        try:
            await command.execute(inputs)
        except ValueError as error:
            assert str(error) == ("Workflow tasks do not match graph nodes. Missing: ['task-2']. Unexpected: [].")
        else:
            raise AssertionError("Expected a task mismatch error")

    asyncio.run(scenario())


def test_run_workflow_rejects_unexpected_tasks(
    tmp_path: Path,
) -> None:
    async def scenario() -> None:
        tasks = {
            "task-1": create_task("task-1"),
            "task-2": create_task("task-2"),
        }
        inputs = create_inputs(
            tmp_path,
            tasks,
            nodes=["task-1"],
        )

        command = create_command()

        try:
            await command.execute(inputs)
        except ValueError as error:
            assert str(error) == ("Workflow tasks do not match graph nodes. Missing: []. Unexpected: ['task-2'].")
        else:
            raise AssertionError("Expected a task mismatch error")

    asyncio.run(scenario())


def test_run_workflow_fails_task_when_tester_fails_and_fixer_cannot_find_target(
    tmp_path: Path,
) -> None:
    async def scenario() -> None:
        task = create_task(
            "task-1",
            participants=[
                {
                    "type": "target",
                    "fqn": "app.services.ExampleService",
                    "interface": "class ExampleService: ...",
                },
            ],
            gherkin=[
                {
                    "name": "Scenario without matching target",
                    "fqn": ["app.services.UnknownService"],
                    "given": [],
                    "when": [],
                    "then": [],
                },
            ],
        )
        inputs = create_inputs(tmp_path, {"task-1": task})

        researcher = create_agent()
        implementer = create_agent(
            create_agent_result(
                final={"target_file": "src/example.py"},
            ),
        )
        tester = create_agent(
            create_agent_result(
                final={"status": AgentTestResultStatus.FAILED},
            ),
        )
        fixer = create_agent()

        command = create_command(
            researcher,
            implementer,
            tester,
            fixer,
        )

        result = await command.execute(inputs)

        assert result["status"] == {
            "task-1": TaskStatus.ERROR,
        }
        assert result["messages"] == [
            {
                "role": "system",
                "content": ("Task task-1 failed: ValueError: Cannot find implementer result for the failed scenario"),
            },
        ]
        fixer.run.assert_not_awaited()

    asyncio.run(scenario())


def test_run_workflow_executes_fixer_when_tester_fails(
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

        inputs = create_inputs(tmp_path)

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

        command = create_command(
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

        assert result["status"] == {"task-1": TaskStatus.SUCCESS}
        assert result["messages"] == [
            "research message",
            "implementation message",
            "test failed",
            "fixer message",
        ]
        assert result["metrics"][:4] == [
            {"tokens": 10},
            {"tokens": 20},
            {"tokens": 30},
            {"tokens": 40},
        ]

    asyncio.run(scenario())


def test_run_workflow_uses_all_related_interfaces(
    tmp_path: Path,
) -> None:
    async def scenario() -> None:
        task = create_task(
            "task-1",
            participants=[
                {
                    "type": "target",
                    "fqn": "app.services.ExampleService",
                    "interface": "class ExampleService: ...",
                },
                {
                    "type": "related",
                    "fqn": "app.repositories.FirstRepository",
                    "interface": "class FirstRepository: ...",
                },
                {
                    "type": "related",
                    "fqn": "app.repositories.SecondRepository",
                    "interface": "class SecondRepository: ...",
                },
            ],
        )
        inputs = create_inputs(tmp_path, {"task-1": task})

        implementer = create_agent(
            create_agent_result(
                final={"target_file": "src/example.py"},
            ),
        )
        command = create_command(implementer=implementer)

        await command.execute(inputs)

        implementer_inputs = implementer.run.await_args.args[0]

        assert implementer_inputs["related_interfaces"] == [
            "class FirstRepository: ...",
            "class SecondRepository: ...",
        ]

    asyncio.run(scenario())


def test_run_workflow_records_error_and_continues(
    tmp_path: Path,
) -> None:
    async def scenario() -> None:
        tasks = {
            "task-1": create_task("task-1"),
            "task-2": create_task("task-2"),
        }
        inputs = create_inputs(
            tmp_path,
            tasks,
            nodes=["task-1", "task-2"],
        )

        researcher = create_agent()
        researcher.run.side_effect = [
            RuntimeError("Research failed"),
            create_agent_result(),
        ]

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

        command = create_command(
            researcher,
            implementer,
            tester,
        )

        result = await command.execute(inputs)

        assert result["status"] == {
            "task-1": TaskStatus.ERROR,
            "task-2": TaskStatus.SUCCESS,
        }
        assert result["messages"][0] == {
            "role": "system",
            "content": "Task task-1 failed: RuntimeError: Research failed",
        }
        assert researcher.run.await_count == 2
        assert implementer.run.await_count == 1
        assert tester.run.await_count == 1

    asyncio.run(scenario())


def test_run_workflow_with_empty_graph(tmp_path: Path) -> None:
    async def scenario() -> None:
        inputs = create_inputs(
            tmp_path,
            tasks={},
            nodes=[],
            edges=[],
        )

        command = create_command()

        result = await command.execute(inputs)

        assert result["status"] == {}
        assert result["messages"] == []
        assert result["metrics"][0]["name"] == "workflow_duration"
        assert result["metrics"][0]["value"] >= 0

    asyncio.run(scenario())
