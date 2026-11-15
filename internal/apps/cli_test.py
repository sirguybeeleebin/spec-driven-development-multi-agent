import argparse
import json
import socket
import threading
from contextlib import contextmanager
from pathlib import Path

import pytest

from internal.apps.cli import (
    cmd_create_task,
    cmd_info,
    cmd_init,
    cmd_run_task,
    cmd_run_workflow,
    parse_cli_args,
)
from internal.models import Commands
from internal.models.cli import TaskSectionActions, TaskSectionStatuses


@contextmanager
def ipc_server(tmp_path, responses):
    socket_path = tmp_path / "sddma.sock"
    requests = []
    errors = []
    ready = threading.Event()

    def serve():
        try:
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as server:
                server.bind(str(socket_path))
                server.listen()
                server.settimeout(0.2)
                ready.set()

                for response in responses:
                    try:
                        connection, _ = server.accept()
                    except TimeoutError:
                        break

                    with connection:
                        data = b""

                        while b"\n" not in data:
                            chunk = connection.recv(65536)

                            if not chunk:
                                break

                            data += chunk

                        if not data:
                            continue

                        requests.append(json.loads(data.split(b"\n", 1)[0]))

                        connection.sendall(json.dumps(response).encode("utf-8") + b"\n")

        except Exception as error:
            errors.append(error)
        finally:
            ready.set()

    thread = threading.Thread(target=serve, daemon=True)
    thread.start()

    if not ready.wait(timeout=5):
        pytest.fail("IPC server did not start")

    if errors:
        raise errors[0]

    try:
        yield socket_path, requests
    finally:
        thread.join(timeout=2)

        if errors:
            raise errors[0]


def task_section_request(
    root,
    task_id,
    action,
    section="task",
    item_id=0,
    comment="",
    content="",
):
    return {
        "command": Commands.RUN_TASK_SECTION.value,
        "root": str(root),
        "args": {
            "task_id": task_id,
            "action": action.value,
            "section": section,
            "item_id": item_id,
            "comment": comment,
            "content": content,
        },
    }


def test_cmd_info_prints_available_commands(capsys):
    cmd_info(argparse.Namespace())

    output = capsys.readouterr().out

    assert "COMMAND" in output
    assert "DESCRIPTION" in output
    assert "EXAMPLE" in output
    assert "info" in output
    assert "init" in output
    assert "create task <task_id>" in output
    assert "run task <task_id>" in output
    assert "run workflow <workflow_id>" in output
    assert "sddma info" in output


def test_cmd_init_creates_project_structure(tmp_path, capsys):
    root = tmp_path / "project"

    cmd_init(argparse.Namespace(root=root))

    assert root.is_dir()
    assert (root / "AGENT.md").is_file()
    assert (root / "AGENT.yaml").is_file()

    for directory in ("tasks", "workflows", "skills", "data"):
        assert (root / directory).is_dir()

    assert f"Initialized SDDMA project at {root}" in capsys.readouterr().out


def test_cmd_init_does_not_overwrite_existing_files(tmp_path):
    root = tmp_path / "project"
    root.mkdir()

    agent_file = root / "AGENT.md"
    agent_file.write_text("existing constitution", encoding="utf-8")

    config_file = root / "AGENT.yaml"
    config_file.write_text("existing config", encoding="utf-8")

    cmd_init(argparse.Namespace(root=root))

    assert agent_file.read_text(encoding="utf-8") == "existing constitution"
    assert config_file.read_text(encoding="utf-8") == "existing config"


def test_cmd_run_task_sends_request_and_prints_result(tmp_path, capsys):
    response = {"status": "completed", "task_id": "001_create_user"}

    with ipc_server(tmp_path, [response]) as (socket_path, requests):
        args = argparse.Namespace(
            root=tmp_path,
            socket_path=socket_path,
            task_id="001_create_user",
        )

        cmd_run_task(args)

    assert requests == [
        {
            "command": Commands.RUN_TASK.value,
            "root": str(tmp_path),
            "args": {
                "task_id": "001_create_user",
            },
        }
    ]

    assert str(response) in capsys.readouterr().out


def test_cmd_run_workflow_sends_request_and_prints_result(tmp_path, capsys):
    response = {"status": "completed", "workflow_id": "001_end_to_end"}

    with ipc_server(tmp_path, [response]) as (socket_path, requests):
        args = argparse.Namespace(
            root=tmp_path,
            socket_path=socket_path,
            workflow_id="001_end_to_end",
        )

        cmd_run_workflow(args)

    assert requests == [
        {
            "command": Commands.RUN_WORKFLOW.value,
            "root": str(tmp_path),
            "args": {
                "workflow_id": "001_end_to_end",
            },
        }
    ]

    assert str(response) in capsys.readouterr().out


def test_cmd_create_task_processes_all_sections(
    tmp_path,
    monkeypatch,
    capsys,
):
    responses = [
        {
            "status": TaskSectionStatuses.DESCRIPTION_REQUIRED.value,
            "message": "Describe the task section.",
            "section": "task",
            "item_id": 0,
        },
        {
            "status": TaskSectionStatuses.REVIEW_REQUIRED.value,
            "section": "task",
            "item_id": 0,
            "content": "Create a user",
        },
        {
            "status": TaskSectionStatuses.COMPLETED.value,
            "section": "task",
            "item_id": 0,
            "content": "Create a user",
        },
        {
            "status": TaskSectionStatuses.REVIEW_REQUIRED.value,
            "section": "participants",
            "item_id": 0,
            "content": "UserRepository",
        },
        {
            "status": TaskSectionStatuses.COMPLETED.value,
            "section": "participants",
            "item_id": 0,
            "content": "UserRepository",
        },
        {
            "status": TaskSectionStatuses.REVIEW_REQUIRED.value,
            "section": "sequence",
            "item_id": 0,
            "content": "Create user sequence",
        },
        {
            "status": TaskSectionStatuses.COMPLETED.value,
            "section": "sequence",
            "item_id": 0,
            "content": "Create user sequence",
        },
        {
            "status": TaskSectionStatuses.REVIEW_REQUIRED.value,
            "section": "gherkins",
            "item_id": 0,
            "content": "User creation scenario",
        },
        {
            "status": TaskSectionStatuses.COMPLETED.value,
            "section": "gherkins",
            "item_id": 0,
            "content": "User creation scenario",
        },
    ]

    user_inputs = iter(
        [
            "Create a user",
            "1",
            "UserRepository",
            "1",
            "2",
            "Create user sequence",
            "1",
            "2",
            "User creation scenario",
            "1",
            "2",
        ]
    )
    monkeypatch.setattr("builtins.input", lambda _: next(user_inputs))

    with ipc_server(tmp_path, responses) as (socket_path, requests):
        args = argparse.Namespace(
            root=tmp_path,
            socket_path=socket_path,
            task_id="001_create_user",
        )

        cmd_create_task(args)

    assert requests == [
        task_section_request(
            tmp_path,
            "001_create_user",
            TaskSectionActions.START,
        ),
        task_section_request(
            tmp_path,
            "001_create_user",
            TaskSectionActions.DESCRIBE,
            content="Create a user",
        ),
        task_section_request(
            tmp_path,
            "001_create_user",
            TaskSectionActions.APPROVE,
            content="Create a user",
        ),
        task_section_request(
            tmp_path,
            "001_create_user",
            TaskSectionActions.DESCRIBE,
            section="participants",
            content="UserRepository",
        ),
        task_section_request(
            tmp_path,
            "001_create_user",
            TaskSectionActions.APPROVE,
            section="participants",
            content="UserRepository",
        ),
        task_section_request(
            tmp_path,
            "001_create_user",
            TaskSectionActions.DESCRIBE,
            section="sequence",
            content="Create user sequence",
        ),
        task_section_request(
            tmp_path,
            "001_create_user",
            TaskSectionActions.APPROVE,
            section="sequence",
            content="Create user sequence",
        ),
        task_section_request(
            tmp_path,
            "001_create_user",
            TaskSectionActions.DESCRIBE,
            section="gherkins",
            content="User creation scenario",
        ),
        task_section_request(
            tmp_path,
            "001_create_user",
            TaskSectionActions.APPROVE,
            section="gherkins",
            content="User creation scenario",
        ),
    ]

    output = capsys.readouterr().out

    assert "Task creation completed" in output
    assert "Add another item to participants?" in output
    assert "Add another item to sequence?" in output
    assert "Add another item to gherkins?" in output


def test_cmd_create_task_sends_revision_request(
    tmp_path,
    monkeypatch,
    capsys,
):
    responses = [
        {
            "status": TaskSectionStatuses.DESCRIPTION_REQUIRED.value,
            "message": "Describe the goal",
            "section": "task",
            "item_id": 0,
        },
        {
            "status": TaskSectionStatuses.REVIEW_REQUIRED.value,
            "section": "task",
            "item_id": 0,
            "content": "Create a user",
        },
        {
            "status": TaskSectionStatuses.REVIEW_REQUIRED.value,
            "section": "task",
            "item_id": 0,
            "content": "Create a user account",
        },
        {
            "status": TaskSectionStatuses.COMPLETED.value,
            "section": "task",
            "item_id": 0,
            "content": "Create a user account",
        },
        {
            "status": TaskSectionStatuses.FAILED.value,
            "error": "Stop test after task section",
        },
    ]

    user_inputs = iter(
        [
            "Create a user",
            "2",
            "Make the goal more specific",
            "1",
            "Describe participants",
        ]
    )
    monkeypatch.setattr("builtins.input", lambda _: next(user_inputs))

    with ipc_server(tmp_path, responses) as (socket_path, requests):
        args = argparse.Namespace(
            root=tmp_path,
            socket_path=socket_path,
            task_id="001_create_user",
        )

        cmd_create_task(args)

    assert requests == [
        task_section_request(
            tmp_path,
            "001_create_user",
            TaskSectionActions.START,
        ),
        task_section_request(
            tmp_path,
            "001_create_user",
            TaskSectionActions.DESCRIBE,
            content="Create a user",
        ),
        task_section_request(
            tmp_path,
            "001_create_user",
            TaskSectionActions.REVISE,
            comment="Make the goal more specific",
            content="Create a user",
        ),
        task_section_request(
            tmp_path,
            "001_create_user",
            TaskSectionActions.APPROVE,
            content="Create a user account",
        ),
        task_section_request(
            tmp_path,
            "001_create_user",
            TaskSectionActions.DESCRIBE,
            section="participants",
            content="Describe participants",
        ),
    ]

    output = capsys.readouterr().out

    assert "Section: task" in output
    assert "Create a user" in output
    assert "Create a user account" in output
    assert "Task creation failed:" in output


def test_cmd_create_task_adds_another_item_to_current_section(
    tmp_path,
    monkeypatch,
    capsys,
):
    responses = [
        {
            "status": TaskSectionStatuses.DESCRIPTION_REQUIRED.value,
            "message": "Describe the next participant",
            "section": "participants",
            "item_id": 2,
        },
        {
            "status": TaskSectionStatuses.REVIEW_REQUIRED.value,
            "section": "participants",
            "item_id": 2,
            "content": "UserRepository",
        },
        {
            "status": TaskSectionStatuses.COMPLETED.value,
            "section": "participants",
            "item_id": 2,
        },
        {
            "status": TaskSectionStatuses.REVIEW_REQUIRED.value,
            "section": "participants",
            "item_id": 3,
            "content": "UserService",
        },
        {
            "status": TaskSectionStatuses.COMPLETED.value,
            "section": "participants",
            "item_id": 3,
        },
        {
            "status": TaskSectionStatuses.FAILED.value,
            "error": "Stop test after participants section",
        },
    ]

    user_inputs = iter(
        [
            "Describe UserRepository",
            "1",
            "1",
            "Describe UserService",
            "1",
            "2",
            "Describe sequence",
        ]
    )
    monkeypatch.setattr("builtins.input", lambda _: next(user_inputs))

    with ipc_server(tmp_path, responses) as (socket_path, requests):
        args = argparse.Namespace(
            root=tmp_path,
            socket_path=socket_path,
            task_id="001_create_user",
        )

        cmd_create_task(args)

    assert requests == [
        task_section_request(
            tmp_path,
            "001_create_user",
            TaskSectionActions.START,
        ),
        task_section_request(
            tmp_path,
            "001_create_user",
            TaskSectionActions.DESCRIBE,
            section="participants",
            item_id=2,
            content="Describe UserRepository",
        ),
        task_section_request(
            tmp_path,
            "001_create_user",
            TaskSectionActions.APPROVE,
            section="participants",
            item_id=2,
            content="UserRepository",
        ),
        task_section_request(
            tmp_path,
            "001_create_user",
            TaskSectionActions.DESCRIBE,
            section="participants",
            item_id=3,
            content="Describe UserService",
        ),
        task_section_request(
            tmp_path,
            "001_create_user",
            TaskSectionActions.APPROVE,
            section="participants",
            item_id=3,
            content="UserService",
        ),
        task_section_request(
            tmp_path,
            "001_create_user",
            TaskSectionActions.DESCRIBE,
            section="sequence",
            content="Describe sequence",
        ),
    ]

    output = capsys.readouterr().out

    assert "Add another item to participants?" in output
    assert "Task creation failed:" in output


def test_cmd_create_task_returns_on_invalid_review_choice(
    tmp_path,
    monkeypatch,
    capsys,
):
    responses = [
        {
            "status": TaskSectionStatuses.DESCRIPTION_REQUIRED.value,
            "message": "Describe the goal",
            "section": "task",
            "item_id": 0,
        },
        {
            "status": TaskSectionStatuses.REVIEW_REQUIRED.value,
            "section": "task",
            "item_id": 0,
            "content": "Create a user",
        },
    ]

    user_inputs = iter(["Create a user", "invalid"])
    monkeypatch.setattr("builtins.input", lambda _: next(user_inputs))

    with ipc_server(tmp_path, responses) as (socket_path, requests):
        args = argparse.Namespace(
            root=tmp_path,
            socket_path=socket_path,
            task_id="001_create_user",
        )

        cmd_create_task(args)

    assert len(requests) == 2
    assert "Invalid choice" in capsys.readouterr().out


def test_cmd_create_task_returns_on_invalid_add_item_choice(
    tmp_path,
    monkeypatch,
    capsys,
):
    responses = [
        {
            "status": TaskSectionStatuses.DESCRIPTION_REQUIRED.value,
            "message": "Describe the participant",
            "section": "participants",
            "item_id": 0,
        },
        {
            "status": TaskSectionStatuses.REVIEW_REQUIRED.value,
            "section": "participants",
            "item_id": 0,
            "content": "UserRepository",
        },
        {
            "status": TaskSectionStatuses.COMPLETED.value,
            "section": "participants",
            "item_id": 0,
        },
    ]

    user_inputs = iter(
        [
            "Describe UserRepository",
            "1",
            "invalid",
        ]
    )
    monkeypatch.setattr("builtins.input", lambda _: next(user_inputs))

    with ipc_server(tmp_path, responses) as (socket_path, requests):
        args = argparse.Namespace(
            root=tmp_path,
            socket_path=socket_path,
            task_id="001_create_user",
        )

        cmd_create_task(args)

    assert len(requests) == 3
    assert "Invalid choice" in capsys.readouterr().out


def test_cmd_create_task_prints_error_when_creation_fails(
    tmp_path,
    monkeypatch,
    capsys,
):
    responses = [
        {
            "status": TaskSectionStatuses.DESCRIPTION_REQUIRED.value,
            "message": "Describe the goal",
            "section": "task",
            "item_id": 0,
        },
        {
            "status": TaskSectionStatuses.FAILED.value,
            "error": "Unable to create task section",
        },
    ]

    monkeypatch.setattr("builtins.input", lambda _: "Create a user")

    with ipc_server(tmp_path, responses) as (socket_path, requests):
        args = argparse.Namespace(
            root=tmp_path,
            socket_path=socket_path,
            task_id="001_create_user",
        )

        cmd_create_task(args)

    assert len(requests) == 2

    output = capsys.readouterr().out

    assert "Task creation failed:" in output
    assert "Unable to create task section" in output


def test_cmd_create_task_prints_unexpected_response(
    tmp_path,
    monkeypatch,
    capsys,
):
    responses = [
        {
            "status": TaskSectionStatuses.DESCRIPTION_REQUIRED.value,
            "message": "Describe the goal",
            "section": "task",
            "item_id": 0,
        },
        {
            "status": "unexpected",
            "message": "Unexpected server response",
        },
    ]

    monkeypatch.setattr("builtins.input", lambda _: "Create a user")

    with ipc_server(tmp_path, responses) as (socket_path, requests):
        args = argparse.Namespace(
            root=tmp_path,
            socket_path=socket_path,
            task_id="001_create_user",
        )

        cmd_create_task(args)

    assert len(requests) == 2
    assert str(responses[1]) in capsys.readouterr().out


def test_parse_cli_args_parses_info_command():
    args = parse_cli_args(["info"])

    assert args.command == "info"
    assert args.func is cmd_info


def test_parse_cli_args_parses_init_command():
    args = parse_cli_args(["--root", "./project", "init"])

    assert args.command == "init"
    assert args.root == Path("./project")
    assert args.func is cmd_init


def test_parse_cli_args_parses_create_task_command():
    args = parse_cli_args(
        [
            "--root",
            "./project",
            "--socket-path",
            "/tmp/test.sock",
            "create",
            "task",
            "001_create_user",
        ]
    )

    assert args.command == "create"
    assert args.create_command == "task"
    assert args.root == Path("./project")
    assert args.socket_path == Path("/tmp/test.sock")
    assert args.task_id == "001_create_user"
    assert not hasattr(args, "section")
    assert args.func is cmd_create_task


def test_parse_cli_args_parses_run_task_command():
    args = parse_cli_args(
        [
            "--root",
            "./project",
            "run",
            "task",
            "001_create_user",
        ]
    )

    assert args.command == "run"
    assert args.run_command == "task"
    assert args.root == Path("./project")
    assert args.task_id == "001_create_user"
    assert args.func is cmd_run_task


def test_parse_cli_args_parses_run_workflow_command():
    args = parse_cli_args(
        [
            "--root",
            "./project",
            "run",
            "workflow",
            "001_end_to_end",
        ]
    )

    assert args.command == "run"
    assert args.run_command == "workflow"
    assert args.root == Path("./project")
    assert args.workflow_id == "001_end_to_end"
    assert args.func is cmd_run_workflow


def test_parse_cli_args_uses_default_values():
    args = parse_cli_args(["run", "task", "001_create_user"])

    assert args.root == Path.cwd()
    assert args.socket_path == Path("/tmp/sddma.sock")


def test_parse_cli_args_requires_command():
    with pytest.raises(SystemExit):
        parse_cli_args([])


def test_parse_cli_args_requires_create_subcommand():
    with pytest.raises(SystemExit):
        parse_cli_args(["create"])


def test_parse_cli_args_requires_run_subcommand():
    with pytest.raises(SystemExit):
        parse_cli_args(["run"])
