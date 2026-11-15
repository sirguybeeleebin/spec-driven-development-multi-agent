from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

import internal.apps.cli as cli


class StubIPCChannel:
    instances: list[StubIPCChannel] = []

    def __init__(
        self,
        *,
        loop: asyncio.AbstractEventLoop,
        socket_path: Path,
    ) -> None:
        self.loop = loop
        self.socket_path = socket_path
        self.entered = False
        self.exited = False
        self.instances.append(self)

    async def __aenter__(self) -> StubIPCChannel:
        self.entered = True
        return self

    async def __aexit__(self, exc_type, exc, traceback) -> None:
        self.exited = True


class StubIPCClient:
    instances: list[StubIPCClient] = []

    def __init__(
        self,
        *,
        channel: StubIPCChannel,
        root: Path,
    ) -> None:
        self.channel = channel
        self.root = root
        self.instances.append(self)


class StubClient:
    instances: list[StubClient] = []

    def __init__(self, client: StubIPCClient) -> None:
        self.client = client
        self.executed_args = None
        self.instances.append(self)

    async def execute(self, *args):
        self.executed_args = args

        for message in (
            {"type": "accepted"},
            {"type": "completed"},
        ):
            yield message


class StubTaskBuilder:
    instances: list[StubTaskBuilder] = []

    def __init__(self, **kwargs) -> None:
        self.kwargs = kwargs
        self.ran = False
        self.instances.append(self)

    async def run_async(self) -> None:
        self.ran = True


@pytest.fixture(autouse=True)
def reset_stubs(monkeypatch):
    StubIPCChannel.instances.clear()
    StubIPCClient.instances.clear()
    StubClient.instances.clear()
    StubTaskBuilder.instances.clear()

    monkeypatch.setattr(cli, "IPCChannel", StubIPCChannel)
    monkeypatch.setattr(cli, "IPCClient", StubIPCClient)


@pytest.fixture
def root(tmp_path: Path) -> Path:
    return tmp_path


@pytest.fixture
def socket_path(tmp_path: Path) -> Path:
    return tmp_path / ".sddma.sock"


def parse_args(monkeypatch, *args: str) -> argparse.Namespace:
    monkeypatch.setattr("sys.argv", ["sddma", *args])
    return cli.parse_cli_args()


def test_parse_cli_args_uses_defaults(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)

    args = parse_args(monkeypatch, "info")

    assert args.command == cli.CLICommands.INFO
    assert args.root == tmp_path
    assert args.socket_path == tmp_path / ".sddma.sock"


def test_parse_cli_args_uses_custom_paths(monkeypatch, tmp_path):
    root = tmp_path / "project"
    socket_path = tmp_path / "custom.sock"

    args = parse_args(
        monkeypatch,
        "--root",
        str(root),
        "--socket-path",
        str(socket_path),
        "info",
    )

    assert args.root == root
    assert args.socket_path == socket_path


@pytest.mark.parametrize(
    ("argv", "command", "operation", "argument", "value"),
    [
        (
            ("task", "build", "task-1"),
            cli.CLICommands.TASK,
            cli.TaskActions.BUILD,
            "task_id",
            "task-1",
        ),
        (
            ("task", "run", "task-1"),
            cli.CLICommands.TASK,
            cli.TaskActions.RUN,
            "task_id",
            "task-1",
        ),
        (
            ("workflow", "run", "workflow-1"),
            cli.CLICommands.WORKFLOW,
            cli.WorkflowActions.RUN,
            "workflow_id",
            "workflow-1",
        ),
        (
            ("execution", "cancel", "execution-1"),
            cli.CLICommands.EXECUTION,
            cli.ExecutionActions.CANCEL,
            "execution_id",
            "execution-1",
        ),
    ],
)
def test_parse_cli_args_parses_commands(
    monkeypatch,
    argv,
    command,
    operation,
    argument,
    value,
):
    args = parse_args(monkeypatch, *argv)

    assert args.command == command
    assert args.operation == operation
    assert getattr(args, argument) == value


@pytest.mark.parametrize(
    ("argv", "command", "operation"),
    [
        (
            ("task", "build", "task-1"),
            cli.CLICommands.TASK,
            cli.TaskActions.BUILD,
        ),
        (
            ("task", "run", "task-1"),
            cli.CLICommands.TASK,
            cli.TaskActions.RUN,
        ),
        (
            ("workflow", "run", "workflow-1"),
            cli.CLICommands.WORKFLOW,
            cli.WorkflowActions.RUN,
        ),
        (
            ("execution", "list"),
            cli.CLICommands.EXECUTION,
            cli.ExecutionActions.LIST,
        ),
        (
            ("execution", "cancel", "execution-1"),
            cli.CLICommands.EXECUTION,
            cli.ExecutionActions.CANCEL,
        ),
    ],
)
def test_run_cli_command_dispatches(
    monkeypatch,
    root,
    socket_path,
    argv,
    command,
    operation,
):
    args = parse_args(
        monkeypatch,
        "--root",
        str(root),
        "--socket-path",
        str(socket_path),
        *argv,
    )

    if command == cli.CLICommands.TASK and operation == cli.TaskActions.BUILD:
        monkeypatch.setattr(cli, "TaskBuilder", StubTaskBuilder)
        monkeypatch.setattr(cli, "SpecificationGetStateClient", StubClient)
        monkeypatch.setattr(cli, "SpecificationGetNodeClient", StubClient)
        monkeypatch.setattr(cli, "SpecificationSelectNodeClient", StubClient)
        monkeypatch.setattr(cli, "SpecificationAddNodeClient", StubClient)
        monkeypatch.setattr(cli, "SpecificationDeleteNodeClient", StubClient)
        monkeypatch.setattr(cli, "SpecificationUpdateLeafClient", StubClient)
        monkeypatch.setattr(cli, "SpecificationApproveLeafClient", StubClient)
        monkeypatch.setattr(cli, "SpecificationSendMessageClient", StubClient)
        monkeypatch.setattr(cli, "SpecificationPreviewClient", StubClient)
        monkeypatch.setattr(cli, "SpecificationSaveClient", StubClient)

    elif command == cli.CLICommands.TASK:
        monkeypatch.setattr(cli, "TaskRunClient", StubClient)

    elif command == cli.CLICommands.WORKFLOW:
        monkeypatch.setattr(cli, "WorkflowRunClient", StubClient)

    elif operation == cli.ExecutionActions.LIST:
        monkeypatch.setattr(cli, "ExecutionListClient", StubClient)

    else:
        monkeypatch.setattr(cli, "ExecutionCancelClient", StubClient)

    asyncio.run(cli.run_cli_command(args))

    assert len(StubIPCChannel.instances) == 1

    channel = StubIPCChannel.instances[0]
    assert channel.socket_path == socket_path
    assert channel.entered
    assert channel.exited

    assert len(StubIPCClient.instances) == 1
    ipc_client = StubIPCClient.instances[0]
    assert ipc_client.root == root

    if command == cli.CLICommands.TASK and operation == cli.TaskActions.BUILD:
        builder = StubTaskBuilder.instances[0]

        assert builder.ran
        assert builder.kwargs["task_id"] == "task-1"
        assert builder.kwargs["get_state_client"].client is ipc_client
        assert builder.kwargs["get_node_client"].client is ipc_client
        assert builder.kwargs["select_node_client"].client is ipc_client
        assert builder.kwargs["add_node_client"].client is ipc_client
        assert builder.kwargs["delete_node_client"].client is ipc_client
        assert builder.kwargs["update_leaf_client"].client is ipc_client
        assert builder.kwargs["approve_leaf_client"].client is ipc_client
        assert builder.kwargs["send_message_client"].client is ipc_client
        assert builder.kwargs["preview_client"].client is ipc_client
        assert builder.kwargs["save_client"].client is ipc_client
    else:
        client = StubClient.instances[0]

        if command == cli.CLICommands.TASK:
            assert client.executed_args == ("task-1",)

        elif command == cli.CLICommands.WORKFLOW:
            assert client.executed_args == ("workflow-1",)

        elif operation == cli.ExecutionActions.LIST:
            assert client.executed_args == ()

        else:
            assert client.executed_args == ("execution-1",)


def test_info_prints_commands(capsys):
    asyncio.run(cli.info())

    output = capsys.readouterr().out

    assert "Command" in output
    assert "Example" in output
    assert "sddma info" in output
    assert "sddma task build task-1" in output
    assert "sddma task run task-1" in output
    assert "sddma workflow run workflow-1" in output
    assert "sddma execution list" in output
    assert "sddma execution cancel execution-1" in output


@pytest.mark.parametrize(
    ("client_name", "method_name", "args", "expected"),
    [
        (
            "TaskRunClient",
            "task_run",
            {"task_id": "task-1"},
            ("task-1",),
        ),
        (
            "WorkflowRunClient",
            "workflow_run",
            {"workflow_id": "workflow-1"},
            ("workflow-1",),
        ),
        (
            "ExecutionListClient",
            "execution_list",
            {},
            (),
        ),
        (
            "ExecutionCancelClient",
            "execution_cancel",
            {"execution_id": "execution-1"},
            ("execution-1",),
        ),
    ],
)
def test_client_commands_print_json_messages(
    monkeypatch,
    root,
    socket_path,
    capsys,
    client_name,
    method_name,
    args,
    expected,
):
    monkeypatch.setattr(cli, client_name, StubClient)

    command = getattr(cli, method_name)
    namespace = SimpleNamespace(
        root=root,
        socket_path=socket_path,
        **args,
    )

    asyncio.run(command(namespace))

    output = capsys.readouterr().out.splitlines()

    assert output == [
        json.dumps({"type": "accepted"}, ensure_ascii=False),
        json.dumps({"type": "completed"}, ensure_ascii=False),
    ]

    client = StubClient.instances[0]
    assert client.executed_args == expected


def test_task_build_creates_task_builder(
    monkeypatch,
    root,
    socket_path,
):
    monkeypatch.setattr(cli, "TaskBuilder", StubTaskBuilder)

    client_names = (
        "SpecificationGetStateClient",
        "SpecificationGetNodeClient",
        "SpecificationSelectNodeClient",
        "SpecificationAddNodeClient",
        "SpecificationDeleteNodeClient",
        "SpecificationUpdateLeafClient",
        "SpecificationApproveLeafClient",
        "SpecificationSendMessageClient",
        "SpecificationPreviewClient",
        "SpecificationSaveClient",
    )

    for name in client_names:
        monkeypatch.setattr(cli, name, StubClient)

    args = argparse.Namespace(
        root=root,
        socket_path=socket_path,
        task_id="task-1",
    )

    asyncio.run(cli.task_build(args))

    assert len(StubTaskBuilder.instances) == 1

    builder = StubTaskBuilder.instances[0]

    assert builder.ran
    assert builder.kwargs["task_id"] == "task-1"
    assert set(builder.kwargs) == {
        "task_id",
        "get_state_client",
        "get_node_client",
        "select_node_client",
        "add_node_client",
        "delete_node_client",
        "update_leaf_client",
        "approve_leaf_client",
        "send_message_client",
        "preview_client",
        "save_client",
    }

    assert len(StubIPCChannel.instances) == 1
    assert StubIPCChannel.instances[0].entered
    assert StubIPCChannel.instances[0].exited
