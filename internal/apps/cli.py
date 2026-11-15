import argparse
from pathlib import Path

from internal.ipc import IPCClient
from internal.models import Commands
from internal.models.cli import TaskSectionActions, TaskSectionStatuses

TASK_SECTIONS = ("task", "participants", "sequence", "gherkins")


def cmd_info(args: argparse.Namespace) -> None:
    commands = [
        {
            "number": "1",
            "command": "info",
            "description": "Display available CLI commands",
            "example": "sddma info",
        },
        {
            "number": "2",
            "command": "init",
            "description": "Initialize an SDDMA project",
            "example": "sddma --root ./project init",
        },
        {
            "number": "3",
            "command": "create task <task_id>",
            "description": "Create a task specification",
            "example": "sddma --root ./project create task 001_checkout_service",
        },
        {
            "number": "4",
            "command": "run task <task_id>",
            "description": "Execute a task",
            "example": "sddma --root ./project run task 001_checkout_service",
        },
        {
            "number": "5",
            "command": "run workflow <workflow_id>",
            "description": "Execute a workflow",
            "example": "sddma --root ./project run workflow 001_end_to_end",
        },
    ]

    number_width = max(len(item["number"]) for item in commands)
    command_width = max(len(item["command"]) for item in commands)
    description_width = max(len(item["description"]) for item in commands)
    example_width = max(len(item["example"]) for item in commands)

    separator = f"+-{'-' * number_width}-+-{'-' * command_width}-+-{'-' * description_width}-+-{'-' * example_width}-+"

    print(separator)
    print(
        f"| {'#':>{number_width}} "
        f"| {'COMMAND':<{command_width}} "
        f"| {'DESCRIPTION':<{description_width}} "
        f"| {'EXAMPLE':<{example_width}} |"
    )
    print(separator)

    for item in commands:
        print(
            f"| {item['number']:>{number_width}} "
            f"| {item['command']:<{command_width}} "
            f"| {item['description']:<{description_width}} "
            f"| {item['example']:<{example_width}} |"
        )

    print(separator)


def cmd_init(args: argparse.Namespace) -> None:
    root = args.root

    root.mkdir(parents=True, exist_ok=True)

    (root / "AGENT.md").touch(exist_ok=True)
    (root / "AGENT.yaml").touch(exist_ok=True)

    for directory in ("tasks", "workflows", "skills", "data"):
        (root / directory).mkdir(exist_ok=True)

    print(f"Initialized SDDMA project at {root}")


def cmd_create_task(args: argparse.Namespace) -> None:
    section_index = 0
    item_id = 0
    section = TASK_SECTIONS[section_index]

    request = {
        "command": Commands.RUN_TASK_SECTION,
        "root": str(args.root),
        "args": {
            "task_id": args.task_id,
            "action": TaskSectionActions.START,
            "section": section,
            "item_id": item_id,
            "comment": "",
            "content": "",
        },
    }

    while True:
        with IPCClient(socket_path=args.socket_path) as client:
            result = client.send(request)

        if "error" in result:
            print("Task creation failed:")
            print(result["error"])
            return

        status = result["status"]

        if status == TaskSectionStatuses.DESCRIPTION_REQUIRED:
            section = result["section"]
            section_index = TASK_SECTIONS.index(section)
            item_id = result["item_id"]

            request["args"]["section"] = section
            request["args"]["item_id"] = item_id
            request["args"]["action"] = TaskSectionActions.DESCRIBE
            request["args"]["comment"] = ""

            print(result["message"])
            request["args"]["content"] = input("> ")

        elif status == TaskSectionStatuses.REVIEW_REQUIRED:
            section = result["section"]
            section_index = TASK_SECTIONS.index(section)
            item_id = result["item_id"]

            request["args"]["section"] = section
            request["args"]["item_id"] = item_id
            request["args"]["content"] = result["content"]
            request["args"]["comment"] = ""

            print()
            print(f"Section: {section}")
            print("-" * 40)
            print(result["content"])
            print("-" * 40)
            print()
            print("1. Approve")
            print("2. Comment / Edit")

            choice = input("> ")

            if choice == "1":
                request["args"]["action"] = TaskSectionActions.APPROVE

            elif choice == "2":
                request["args"]["action"] = TaskSectionActions.REVISE
                request["args"]["comment"] = input("Comment: ")

            else:
                print("Invalid choice")
                return

        elif status == TaskSectionStatuses.COMPLETED:
            if section != "task":
                print()
                print(f"Add another item to {section}?")
                print("1. Yes")
                print("2. No")

                choice = input("> ")

                if choice == "1":
                    item_id += 1
                elif choice == "2":
                    section_index += 1
                    item_id = 0
                else:
                    print("Invalid choice")
                    return
            else:
                section_index += 1
                item_id = 0

            if section_index >= len(TASK_SECTIONS):
                print("Task creation completed")
                return

            section = TASK_SECTIONS[section_index]

            request["args"]["section"] = section
            request["args"]["item_id"] = item_id
            request["args"]["action"] = TaskSectionActions.DESCRIBE
            request["args"]["comment"] = ""

            print(f"Describe the {section} section.")
            request["args"]["content"] = input("> ")

        elif status == TaskSectionStatuses.FAILED:
            print("Task creation failed:")
            print(result.get("error", result))
            return

        else:
            print(result)
            return


def cmd_run_task(args: argparse.Namespace) -> None:
    request = {
        "command": Commands.RUN_TASK,
        "root": str(args.root),
        "args": {
            "task_id": args.task_id,
        },
    }

    with IPCClient(socket_path=args.socket_path) as client:
        result = client.send(request)

    print(result)


def cmd_run_workflow(args: argparse.Namespace) -> None:
    request = {
        "command": Commands.RUN_WORKFLOW,
        "root": str(args.root),
        "args": {
            "workflow_id": args.workflow_id,
        },
    }

    with IPCClient(socket_path=args.socket_path) as client:
        result = client.send(request)

    print(result)


def parse_cli_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="sddma")

    parser.add_argument(
        "--root",
        type=Path,
        default=Path.cwd(),
        help="Project root directory",
    )
    parser.add_argument(
        "--socket-path",
        type=Path,
        default=Path("/tmp/sddma.sock"),
        help="Path to the IPC Unix socket",
    )

    subparsers = parser.add_subparsers(
        dest="command",
        required=True,
    )

    info_parser = subparsers.add_parser("info")
    info_parser.set_defaults(func=cmd_info)

    init_parser = subparsers.add_parser("init")
    init_parser.set_defaults(func=cmd_init)

    create_parser = subparsers.add_parser("create")
    create_subparsers = create_parser.add_subparsers(
        dest="create_command",
        required=True,
    )

    create_task_parser = create_subparsers.add_parser("task")
    create_task_parser.add_argument("task_id")
    create_task_parser.set_defaults(func=cmd_create_task)

    run_parser = subparsers.add_parser("run")
    run_subparsers = run_parser.add_subparsers(
        dest="run_command",
        required=True,
    )

    run_task_parser = run_subparsers.add_parser("task")
    run_task_parser.add_argument("task_id")
    run_task_parser.set_defaults(func=cmd_run_task)

    run_workflow_parser = run_subparsers.add_parser("workflow")
    run_workflow_parser.add_argument("workflow_id")
    run_workflow_parser.set_defaults(func=cmd_run_workflow)

    return parser.parse_args(argv)
