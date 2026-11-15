from __future__ import annotations

import asyncio
from argparse import Namespace
from pathlib import Path

import pytest

from internal.apps import cli
from internal.models import Actions, Actors, TaskResponseTypes


@pytest.fixture
def root(tmp_path: Path) -> Path:
    return tmp_path


class FakeIPCClient:
    def __init__(self, socket_path: str) -> None:
        self.socket_path = socket_path

    async def __aenter__(self) -> FakeIPCClient:
        return self

    async def __aexit__(self, exc_type, exc_value, traceback) -> None:
        pass

    async def send(self, data: dict) -> None:
        self.sent_data = data

    async def receive(self) -> dict:
        return {
            "type": TaskResponseTypes.RESULT,
            "data": {"status": "success"},
        }


@pytest.fixture
def fake_ipc_client(monkeypatch):
    clients = []

    def create_client(socket_path: str) -> FakeIPCClient:
        client = FakeIPCClient(socket_path)
        clients.append(client)
        return client

    monkeypatch.setattr(cli, "IPCClient", create_client)

    return clients


def test_parse_cli_args_info(monkeypatch):
    monkeypatch.setattr("sys.argv", ["sddma", "info"])

    args = cli.parse_cli_args()

    assert args.command == "info"


def test_parse_cli_args_init(monkeypatch, root):
    monkeypatch.setattr(
        "sys.argv",
        ["sddma", "--root", str(root), "init"],
    )

    args = cli.parse_cli_args()

    assert args.command == "init"
    assert args.root == root


def test_parse_cli_args_default_paths(monkeypatch):
    monkeypatch.setattr("sys.argv", ["sddma", "info"])

    args = cli.parse_cli_args()

    assert args.root == Path.cwd()
    assert args.command_socket_path == Path.cwd() / ".sddma.command.sock"


@pytest.mark.parametrize(
    ("argv", "expected"),
    [
        (
            ["sddma", "task", "list"],
            {
                "command": "task",
                "action": "list",
            },
        ),
        (
            ["sddma", "task", "run", "task-001"],
            {
                "command": "task",
                "action": "run",
                "task_id": "task-001",
            },
        ),
        (
            ["sddma", "task", "cancel", "execution-001"],
            {
                "command": "task",
                "action": "cancel",
                "execution_id": "execution-001",
            },
        ),
        (
            ["sddma", "workflow", "list"],
            {
                "command": "workflow",
                "action": "list",
            },
        ),
        (
            ["sddma", "workflow", "run", "workflow-001"],
            {
                "command": "workflow",
                "action": "run",
                "workflow_id": "workflow-001",
            },
        ),
        (
            ["sddma", "workflow", "cancel", "execution-001"],
            {
                "command": "workflow",
                "action": "cancel",
                "execution_id": "execution-001",
            },
        ),
        (
            ["sddma", "build", "task-001"],
            {
                "command": "build",
                "task_id": "task-001",
            },
        ),
    ],
)
def test_parse_cli_args_commands(monkeypatch, argv, expected):
    monkeypatch.setattr("sys.argv", argv)

    args = cli.parse_cli_args()

    for key, value in expected.items():
        assert getattr(args, key) == value


def test_parse_cli_args_build_does_not_accept_action(monkeypatch):
    monkeypatch.setattr(
        "sys.argv",
        ["sddma", "build", "task-001", Actions.MESSAGE.value],
    )

    with pytest.raises(SystemExit):
        cli.parse_cli_args()


def test_init_creates_directories_and_files(root):
    asyncio.run(cli.init(root))

    assert (root / "tasks").is_dir()
    assert (root / "workflows").is_dir()
    assert (root / "skills").is_dir()
    assert (root / "data").is_dir()

    assert (root / "AGENT.md").is_file()
    assert (root / "AGENT.yaml").is_file()


def test_init_does_not_overwrite_existing_files(root):
    agent_file = root / "AGENT.md"
    agent_file.write_text("existing content", encoding="utf-8")

    asyncio.run(cli.init(root))

    assert agent_file.read_text(encoding="utf-8") == "existing content"


def test_info(capsys):
    asyncio.run(cli.info())

    output = capsys.readouterr().out

    assert "SDDMA" in output
    assert "task list" in output
    assert "workflow list" in output
    assert "build" in output


def test_send_request_sends_expected_request():
    client = FakeIPCClient("socket.sock")

    result = asyncio.run(
        cli.send_request(
            client,
            Actors.TASK,
            Actions.RUN,
            {
                "task_id": "task-001",
                "root": "/project",
            },
        ),
    )

    assert result == {"status": "success"}
    assert client.sent_data == {
        "actor": Actors.TASK.value,
        "action": Actions.RUN.value,
        "args": [
            {
                "key": "task_id",
                "value": "task-001",
            },
            {
                "key": "root",
                "value": "/project",
            },
        ],
    }


def test_send_request_prints_log(capsys):
    class Client:
        def __init__(self):
            self.responses = iter(
                [
                    {
                        "type": TaskResponseTypes.LOG,
                        "data": {"message": "Running task"},
                    },
                    {
                        "type": TaskResponseTypes.RESULT,
                        "data": {"status": "success"},
                    },
                ],
            )

        async def send(self, data: dict) -> None:
            self.sent_data = data

        async def receive(self) -> dict:
            return next(self.responses)

    client = Client()

    result = asyncio.run(
        cli.send_request(
            client,
            Actors.TASK,
            Actions.RUN,
            {},
        ),
    )

    assert result == {"status": "success"}
    assert "Running task" in capsys.readouterr().out


def test_send_request_raises_on_error():
    class Client:
        async def send(self, data: dict) -> None:
            pass

        async def receive(self) -> dict:
            return {
                "type": TaskResponseTypes.ERROR,
                "error": "Task failed",
            }

    with pytest.raises(RuntimeError, match="Task failed"):
        asyncio.run(
            cli.send_request(
                Client(),
                Actors.TASK,
                Actions.RUN,
                {},
            ),
        )


def test_send_request_rejects_unknown_response_type():
    class Client:
        async def send(self, data: dict) -> None:
            pass

        async def receive(self) -> dict:
            return {
                "type": "UNKNOWN",
                "data": {},
            }

    with pytest.raises(ValueError, match="Unknown response type"):
        asyncio.run(
            cli.send_request(
                Client(),
                Actors.TASK,
                Actions.RUN,
                {},
            ),
        )


@pytest.mark.parametrize(
    ("handler", "handler_args", "expected_actor", "expected_action", "expected_args"),
    [
        (
            cli.list_tasks,
            (Path("socket.sock"),),
            Actors.TASK,
            Actions.LIST,
            {},
        ),
        (
            cli.run_task,
            (Path("/project"), "task-001", Path("socket.sock")),
            Actors.TASK,
            Actions.RUN,
            {
                "root": "/project",
                "task_id": "task-001",
            },
        ),
        (
            cli.cancel_task,
            ("execution-001", Path("socket.sock")),
            Actors.TASK,
            Actions.CANCEL,
            {
                "execution_id": "execution-001",
            },
        ),
        (
            cli.list_workflows,
            (Path("socket.sock"),),
            Actors.WORKFLOW,
            Actions.LIST,
            {},
        ),
        (
            cli.run_workflow,
            (Path("/project"), "workflow-001", Path("socket.sock")),
            Actors.WORKFLOW,
            Actions.RUN,
            {
                "root": "/project",
                "workflow_id": "workflow-001",
            },
        ),
        (
            cli.cancel_workflow,
            ("execution-001", Path("socket.sock")),
            Actors.WORKFLOW,
            Actions.CANCEL,
            {
                "execution_id": "execution-001",
            },
        ),
    ],
)
def test_handlers_send_expected_requests(
    monkeypatch,
    fake_ipc_client,
    handler,
    handler_args,
    expected_actor,
    expected_action,
    expected_args,
):
    requests = []

    async def send_request(client, actor, action, args):
        requests.append(
            {
                "client": client,
                "actor": actor,
                "action": action,
                "args": args,
            },
        )
        return {"status": "success"}

    monkeypatch.setattr(cli, "send_request", send_request)

    asyncio.run(handler(*handler_args))

    assert len(requests) == 1
    assert requests[0]["actor"] == expected_actor
    assert requests[0]["action"] == expected_action
    assert requests[0]["args"] == expected_args


def test_build_task_dispatches_get_state_and_build(
    monkeypatch,
    fake_ipc_client,
    capsys,
):
    requests = []
    responses = iter(
        [
            {
                "sections": ["Goal"],
            },
            {
                "content": "# Task",
            },
        ],
    )
    user_inputs = iter(["1", "6"])

    async def send_request(client, actor, action, args):
        requests.append(
            {
                "actor": actor,
                "action": action,
                "args": args,
            },
        )
        return next(responses)

    async def fake_to_thread(function, *args):
        if function is input:
            return next(user_inputs)

        return function(*args)

    monkeypatch.setattr(cli, "send_request", send_request)
    monkeypatch.setattr(cli.asyncio, "to_thread", fake_to_thread)

    asyncio.run(
        cli.build_task(
            Path("/project"),
            "task-001",
            Path("socket.sock"),
        ),
    )

    assert requests == [
        {
            "actor": Actors.BUILDER,
            "action": Actions.GET_STATE,
            "args": {
                "root": "/project",
                "task_id": "task-001",
            },
        },
        {
            "actor": Actors.BUILDER,
            "action": Actions.BUILD,
            "args": {
                "root": "/project",
                "task_id": "task-001",
            },
        },
    ]

    output = capsys.readouterr().out

    assert "# Task" in output
    assert "Task built: task-001" in output


def test_build_task_exits_when_user_selects_zero(
    monkeypatch,
    fake_ipc_client,
):
    requests = []

    async def send_request(client, actor, action, args):
        requests.append(action)
        return {"sections": ["Goal"]}

    async def fake_to_thread(function, *args):
        return "0"

    monkeypatch.setattr(cli, "send_request", send_request)
    monkeypatch.setattr(cli.asyncio, "to_thread", fake_to_thread)

    asyncio.run(
        cli.build_task(
            Path("/project"),
            "task-001",
            Path("socket.sock"),
        ),
    )

    assert requests == [Actions.GET_STATE]


@pytest.mark.parametrize(
    ("command", "action", "handler_name", "handler_args"),
    [
        (
            "task",
            "list",
            "list_tasks",
            ("command_socket_path",),
        ),
        (
            "task",
            "run",
            "run_task",
            ("root", "task_id", "command_socket_path"),
        ),
        (
            "task",
            "cancel",
            "cancel_task",
            ("execution_id", "command_socket_path"),
        ),
        (
            "workflow",
            "list",
            "list_workflows",
            ("command_socket_path",),
        ),
        (
            "workflow",
            "run",
            "run_workflow",
            ("root", "workflow_id", "command_socket_path"),
        ),
        (
            "workflow",
            "cancel",
            "cancel_workflow",
            ("execution_id", "command_socket_path"),
        ),
    ],
)
def test_run_cli_command_dispatches(
    monkeypatch,
    root,
    command,
    action,
    handler_name,
    handler_args,
):
    received = []

    async def handler(*args):
        received.append(args)

    monkeypatch.setattr(cli, handler_name, handler)

    values = {
        "root": root,
        "command_socket_path": Path("socket.sock"),
        "task_id": "task-001",
        "workflow_id": "workflow-001",
        "execution_id": "execution-001",
        "command": command,
        "action": action,
    }

    args = Namespace(**values)

    asyncio.run(cli.run_cli_command(args))

    assert len(received) == 1
    assert received[0] == tuple(values[name] for name in handler_args)


def test_run_cli_command_dispatches_info(monkeypatch):
    called = False

    async def fake_info():
        nonlocal called
        called = True

    monkeypatch.setattr(cli, "info", fake_info)

    asyncio.run(
        cli.run_cli_command(
            Namespace(command="info"),
        ),
    )

    assert called


def test_run_cli_command_dispatches_init(monkeypatch, root):
    received_root = None

    async def fake_init(value):
        nonlocal received_root
        received_root = value

    monkeypatch.setattr(cli, "init", fake_init)

    asyncio.run(
        cli.run_cli_command(
            Namespace(
                command="init",
                root=root,
            ),
        ),
    )

    assert received_root == root


def test_run_cli_command_dispatches_build(monkeypatch, root):
    received = None

    async def fake_build_task(*args):
        nonlocal received
        received = args

    monkeypatch.setattr(cli, "build_task", fake_build_task)

    asyncio.run(
        cli.run_cli_command(
            Namespace(
                command="build",
                root=root,
                task_id="task-001",
                command_socket_path=Path("socket.sock"),
            ),
        ),
    )

    assert received == (
        root,
        "task-001",
        Path("socket.sock"),
    )
