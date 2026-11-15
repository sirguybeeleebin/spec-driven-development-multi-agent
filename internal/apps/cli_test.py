from __future__ import annotations

import argparse
import asyncio
import json
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from pathlib import Path

import pytest

from internal.apps.cli import (
    build_task,
    info,
    init,
    parse_cli_args,
    task_cancel,
    task_list,
    task_run,
    workflow_cancel,
    workflow_list,
    workflow_run,
)
from internal.models import (
    Actions,
    Actors,
    CLIActions,
    CLICommands,
    MessageTypes,
)


@asynccontextmanager
async def unix_server(
    socket_path: Path,
    handle_request: Callable[[dict], dict],
) -> AsyncIterator[list[dict]]:
    requests = []

    async def handle_connection(
        reader: asyncio.StreamReader,
        writer: asyncio.StreamWriter,
    ) -> None:
        try:
            while line := await reader.readline():
                request = json.loads(line)
                requests.append(request)

                response = handle_request(request)
                writer.write(json.dumps(response).encode("utf-8") + b"\n")
                await writer.drain()
        finally:
            writer.close()
            await writer.wait_closed()

    server = await asyncio.start_unix_server(
        handle_connection,
        path=str(socket_path),
    )

    try:
        yield requests
    finally:
        server.close()
        await server.wait_closed()


def completed_response(request: dict) -> dict:
    return {
        "request_id": request["request_id"],
        "type": MessageTypes.RESPONSE,
        "status": "completed",
        "data": {"result": "success"},
    }


def cli_args(
    root: Path,
    socket_path: Path,
    **kwargs,
) -> argparse.Namespace:
    return argparse.Namespace(
        root=root,
        socket_path=socket_path,
        **kwargs,
    )


def test_parse_cli_args_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "sys.argv",
        [
            "sddma",
            CLICommands.INFO,
        ],
    )

    args = parse_cli_args()

    assert args.command == CLICommands.INFO
    assert args.root == Path.cwd()
    assert args.socket_path == Path(".sddma.sock")


def test_parse_cli_args_custom_paths(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    root = tmp_path / "project"
    socket_path = tmp_path / "server.sock"

    monkeypatch.setattr(
        "sys.argv",
        [
            "sddma",
            "--root",
            str(root),
            "--socket-path",
            str(socket_path),
            CLICommands.TASK,
            CLIActions.RUN,
            "task-001",
        ],
    )

    args = parse_cli_args()

    assert args.command == CLICommands.TASK
    assert args.action == CLIActions.RUN
    assert args.task_id == "task-001"
    assert args.root == root
    assert args.socket_path == socket_path


@pytest.mark.parametrize(
    ("command", "action", "identifier"),
    [
        (CLICommands.TASK, CLIActions.LIST, None),
        (CLICommands.TASK, CLIActions.RUN, "task-001"),
        (CLICommands.TASK, CLIActions.CANCEL, "task-001"),
        (CLICommands.WORKFLOW, CLIActions.LIST, None),
        (CLICommands.WORKFLOW, CLIActions.RUN, "workflow-001"),
        (CLICommands.WORKFLOW, CLIActions.CANCEL, "workflow-001"),
    ],
)
def test_parse_cli_args_operations(
    monkeypatch: pytest.MonkeyPatch,
    command: str,
    action: str,
    identifier: str | None,
) -> None:
    argv = ["sddma", command, action]

    if identifier is not None:
        argv.append(identifier)

    monkeypatch.setattr("sys.argv", argv)

    args = parse_cli_args()

    assert args.command == command
    assert args.action == action

    if command == CLICommands.TASK and identifier is not None:
        assert args.task_id == identifier

    if command == CLICommands.WORKFLOW and identifier is not None:
        assert args.workflow_id == identifier


def test_parse_cli_args_build(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "sys.argv",
        ["sddma", CLICommands.BUILD, "task-001"],
    )

    args = parse_cli_args()

    assert args.command == CLICommands.BUILD
    assert args.task_id == "task-001"


def test_parse_cli_args_missing_command(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("sys.argv", ["sddma"])

    with pytest.raises(SystemExit):
        parse_cli_args()


@pytest.mark.asyncio
async def test_info(capsys: pytest.CaptureFixture[str]) -> None:
    await info(argparse.Namespace())

    output = capsys.readouterr().out

    assert "Command" in output
    assert "Description" in output
    assert "info" in output
    assert "init" in output
    assert "task list" in output
    assert "task run" in output
    assert "task cancel" in output
    assert "workflow list" in output
    assert "workflow run" in output
    assert "workflow cancel" in output
    assert "build" in output


@pytest.mark.asyncio
async def test_init_creates_project(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = tmp_path / "project"

    await init(argparse.Namespace(root=root))

    assert (root / "tasks").is_dir()
    assert (root / "workflows").is_dir()
    assert (root / "skills").is_dir()
    assert (root / "data").is_dir()

    assert (root / "AGENT.md").read_text(encoding="utf-8") == "# Agent\n"
    assert (root / "AGENT.yaml").read_text(encoding="utf-8") == "Agents: {}\nTools: []\n"

    assert str(root.resolve()) in capsys.readouterr().out


@pytest.mark.asyncio
async def test_init_preserves_existing_files(tmp_path: Path) -> None:
    root = tmp_path / "project"
    root.mkdir()

    agent_md = root / "AGENT.md"
    agent_yaml = root / "AGENT.yaml"

    agent_md.write_text("Custom agent instructions\n", encoding="utf-8")
    agent_yaml.write_text("Agents:\n  CUSTOM: {}\n", encoding="utf-8")

    await init(argparse.Namespace(root=root))

    assert agent_md.read_text(encoding="utf-8") == "Custom agent instructions\n"
    assert agent_yaml.read_text(encoding="utf-8") == "Agents:\n  CUSTOM: {}\n"


@pytest.mark.asyncio
async def test_init_is_idempotent(tmp_path: Path) -> None:
    root = tmp_path / "project"
    args = argparse.Namespace(root=root)

    await init(args)
    await init(args)

    assert (root / "AGENT.md").read_text(encoding="utf-8") == "# Agent\n"
    assert (root / "AGENT.yaml").read_text(encoding="utf-8") == ("Agents: {}\nTools: []\n")


@pytest.mark.asyncio
@pytest.mark.parametrize(
    (
        "command",
        "actor",
        "action",
        "identifier_name",
        "identifier",
        "operation",
    ),
    [
        (
            task_list,
            Actors.TASK,
            Actions.LIST,
            None,
            None,
            "Task list failed",
        ),
        (
            task_run,
            Actors.TASK,
            Actions.RUN,
            "task_id",
            "task-001",
            "Task run failed",
        ),
        (
            task_cancel,
            Actors.TASK,
            Actions.CANCEL,
            "task_id",
            "task-001",
            "Task cancel failed",
        ),
        (
            workflow_list,
            Actors.WORKFLOW,
            Actions.LIST,
            None,
            None,
            "Workflow list failed",
        ),
        (
            workflow_run,
            Actors.WORKFLOW,
            Actions.RUN,
            "workflow_id",
            "workflow-001",
            "Workflow run failed",
        ),
        (
            workflow_cancel,
            Actors.WORKFLOW,
            Actions.CANCEL,
            "workflow_id",
            "workflow-001",
            "Workflow cancel failed",
        ),
    ],
)
async def test_ipc_commands(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    command: Callable,
    actor: Actors,
    action: Actions,
    identifier_name: str | None,
    identifier: str | None,
    operation: str,
) -> None:
    socket_path = tmp_path / "server.sock"
    root = tmp_path / "project"

    def handle_request(request: dict) -> dict:
        return completed_response(request)

    async with unix_server(socket_path, handle_request) as requests:
        kwargs = {}

        if identifier_name is not None:
            kwargs[identifier_name] = identifier

        await command(cli_args(root, socket_path, **kwargs))

    assert len(requests) == 1

    request = requests[0]

    assert request["actor"] == actor
    assert request["action"] == action
    assert request["root"] == str(root.resolve())
    assert request["request_id"]

    if identifier_name is None:
        assert request["args"] == {}
    else:
        assert request["args"] == {identifier_name: identifier}

    output = capsys.readouterr().out
    assert "success" in output


@pytest.mark.asyncio
async def test_task_run_prints_events(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    socket_path = tmp_path / "server.sock"

    def handle_request(request: dict) -> dict:
        return completed_response(request)

    async with unix_server(socket_path, handle_request):
        await task_run(
            cli_args(
                tmp_path,
                socket_path,
                task_id="task-001",
            )
        )

    assert "success" in capsys.readouterr().out


@pytest.mark.asyncio
async def test_task_run_raises_on_error(tmp_path: Path) -> None:
    socket_path = tmp_path / "server.sock"

    def handle_request(request: dict) -> dict:
        return {
            "request_id": request["request_id"],
            "type": MessageTypes.ERROR,
            "message": "Task execution failed",
        }

    async with unix_server(socket_path, handle_request):
        with pytest.raises(RuntimeError, match="Task execution failed"):
            await task_run(
                cli_args(
                    tmp_path,
                    socket_path,
                    task_id="task-001",
                )
            )


@pytest.mark.asyncio
async def test_build_task_exit(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    socket_path = tmp_path / "server.sock"

    monkeypatch.setattr("builtins.input", lambda _: "0")

    def handle_request(request: dict) -> dict:
        return completed_response(request)

    async with unix_server(socket_path, handle_request) as requests:
        await build_task(
            cli_args(
                tmp_path,
                socket_path,
                task_id="task-001",
            )
        )

    assert requests == []


@pytest.mark.asyncio
async def test_build_task_actions(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    socket_path = tmp_path / "server.sock"

    inputs = iter(
        [
            "1",
            "2",
            "goal",
            "Build the task goal",
            "3",
            "participants",
            '{"id": "item-001"}',
            "4",
            "participants",
            "item-001",
            "5",
            "participants",
            "item-001",
            "6",
            "participants",
            "7",
            "participants",
            "item-001",
            "8",
            '{"goal": "Build the task"}',
        ]
    )

    monkeypatch.setattr(
        "builtins.input",
        lambda _: next(inputs),
    )

    def handle_request(request: dict) -> dict:
        return completed_response(request)

    async with unix_server(socket_path, handle_request) as requests:
        await build_task(
            cli_args(
                tmp_path,
                socket_path,
                task_id="task-001",
            )
        )

    assert [request["action"] for request in requests] == [
        Actions.GET_STATE,
        Actions.MESSAGE,
        Actions.ADD_ITEM,
        Actions.SELECT_ITEM,
        Actions.APPROVE_ITEM,
        Actions.APPROVE_SECTION,
        Actions.DELETE_ITEM,
        Actions.SAVE,
    ]

    assert all(request["actor"] == Actors.BUILDER for request in requests)

    assert all(request["root"] == str(tmp_path.resolve()) for request in requests)

    assert requests[0]["args"] == {
        "task_id": "task-001",
    }

    assert requests[1]["args"] == {
        "task_id": "task-001",
        "section": "goal",
        "message": "Build the task goal",
    }

    assert requests[2]["args"] == {
        "task_id": "task-001",
        "section": "participants",
        "item": {"id": "item-001"},
    }

    assert requests[3]["args"] == {
        "task_id": "task-001",
        "section": "participants",
        "item_id": "item-001",
    }

    assert requests[4]["args"] == {
        "task_id": "task-001",
        "section": "participants",
        "item_id": "item-001",
    }

    assert requests[5]["args"] == {
        "task_id": "task-001",
        "section": "participants",
    }

    assert requests[6]["args"] == {
        "task_id": "task-001",
        "section": "participants",
        "item_id": "item-001",
    }

    assert requests[7]["args"] == {
        "task_id": "task-001",
        "data": {"goal": "Build the task"},
    }

    assert "success" in capsys.readouterr().out


@pytest.mark.asyncio
async def test_build_task_raises_on_error(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    socket_path = tmp_path / "server.sock"

    monkeypatch.setattr(
        "builtins.input",
        lambda _: "1",
    )

    def handle_request(request: dict) -> dict:
        return {
            "request_id": request["request_id"],
            "type": MessageTypes.ERROR,
            "message": "Builder failed",
        }

    async with unix_server(socket_path, handle_request):
        with pytest.raises(RuntimeError, match="Builder failed"):
            await build_task(
                cli_args(
                    tmp_path,
                    socket_path,
                    task_id="task-001",
                )
            )
