from __future__ import annotations

import argparse
import json
import uuid
from pathlib import Path

from internal.ipc.channel import IPChannel
from internal.models import (
    Actions,
    Actors,
    CLIActions,
    CLICommands,
    MessageTypes,
)


def parse_cli_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="sddma")
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--socket-path", type=Path, default=Path(".sddma.sock"))

    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser(CLICommands.INFO)
    subparsers.add_parser(CLICommands.INIT)

    task_parser = subparsers.add_parser(CLICommands.TASK)
    task_subparsers = task_parser.add_subparsers(
        dest="action",
        required=True,
    )
    task_subparsers.add_parser(CLIActions.LIST)

    task_run_parser = task_subparsers.add_parser(CLIActions.RUN)
    task_run_parser.add_argument("task_id")

    task_cancel_parser = task_subparsers.add_parser(CLIActions.CANCEL)
    task_cancel_parser.add_argument("task_id")

    workflow_parser = subparsers.add_parser(CLICommands.WORKFLOW)
    workflow_subparsers = workflow_parser.add_subparsers(
        dest="action",
        required=True,
    )
    workflow_subparsers.add_parser(CLIActions.LIST)

    workflow_run_parser = workflow_subparsers.add_parser(CLIActions.RUN)
    workflow_run_parser.add_argument("workflow_id")

    workflow_cancel_parser = workflow_subparsers.add_parser(CLIActions.CANCEL)
    workflow_cancel_parser.add_argument("workflow_id")

    build_parser = subparsers.add_parser(CLICommands.BUILD)
    build_parser.add_argument("task_id")

    return parser.parse_args()


async def info(args: argparse.Namespace) -> None:
    commands = [
        (CLICommands.INFO, "Show available commands"),
        (CLICommands.INIT, "Initialize project"),
        (f"{CLICommands.TASK} {CLIActions.LIST}", "List tasks"),
        (f"{CLICommands.TASK} {CLIActions.RUN}", "Run task"),
        (f"{CLICommands.TASK} {CLIActions.CANCEL}", "Cancel task"),
        (f"{CLICommands.WORKFLOW} {CLIActions.LIST}", "List workflows"),
        (f"{CLICommands.WORKFLOW} {CLIActions.RUN}", "Run workflow"),
        (f"{CLICommands.WORKFLOW} {CLIActions.CANCEL}", "Cancel workflow"),
        (CLICommands.BUILD, "Build task interactively"),
    ]

    command_width = max(len(command) for command, _ in commands)
    description_width = max(len(description) for _, description in commands)

    separator = f"+-{'-' * command_width}-+-{'-' * description_width}-+"

    print(separator)
    print(f"| {'Command':<{command_width}} | {'Description':<{description_width}} |")
    print(separator)

    for command, description in commands:
        print(f"| {command:<{command_width}} | {description:<{description_width}} |")

    print(separator)


async def init(args: argparse.Namespace) -> None:
    root = args.root.resolve()

    directories = [
        root / "tasks",
        root / "workflows",
        root / "skills",
        root / "data",
    ]

    files = {
        root / "AGENT.md": "# Agent\n",
        root / "AGENT.yaml": "Agents: {}\nTools: []\n",
    }

    for directory in directories:
        directory.mkdir(parents=True, exist_ok=True)

    for path, content in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch(exist_ok=True)

        if path.stat().st_size == 0:
            path.write_text(content, encoding="utf-8")

    print(f"Initialized project: {root}")


async def task_list(args: argparse.Namespace) -> None:
    request = {
        "request_id": str(uuid.uuid4()),
        "actor": Actors.TASK,
        "action": Actions.LIST,
        "root": str(args.root.resolve()),
        "args": {},
    }

    async with IPChannel(args.socket_path) as channel:
        await channel.send(request)

        while True:
            response = await channel.receive()

            if response["request_id"] != request["request_id"]:
                continue

            match response["type"]:
                case MessageTypes.RESPONSE:
                    if response.get("status") == "completed":
                        print(json.dumps(response.get("data"), ensure_ascii=False, indent=2))
                        return

                case MessageTypes.EVENT:
                    print(response.get("data"))

                case MessageTypes.ERROR:
                    raise RuntimeError(response.get("message", "Task list failed"))


async def task_run(args: argparse.Namespace) -> None:
    request = {
        "request_id": str(uuid.uuid4()),
        "actor": Actors.TASK,
        "action": Actions.RUN,
        "root": str(args.root.resolve()),
        "args": {"task_id": args.task_id},
    }

    async with IPChannel(args.socket_path) as channel:
        await channel.send(request)

        while True:
            response = await channel.receive()

            if response["request_id"] != request["request_id"]:
                continue

            match response["type"]:
                case MessageTypes.RESPONSE:
                    if response.get("status") == "completed":
                        print(json.dumps(response.get("data"), ensure_ascii=False, indent=2))
                        return

                case MessageTypes.EVENT:
                    print(response.get("data"))

                case MessageTypes.ERROR:
                    raise RuntimeError(response.get("message", "Task run failed"))


async def task_cancel(args: argparse.Namespace) -> None:
    request = {
        "request_id": str(uuid.uuid4()),
        "actor": Actors.TASK,
        "action": Actions.CANCEL,
        "root": str(args.root.resolve()),
        "args": {"task_id": args.task_id},
    }

    async with IPChannel(args.socket_path) as channel:
        await channel.send(request)

        while True:
            response = await channel.receive()

            if response["request_id"] != request["request_id"]:
                continue

            match response["type"]:
                case MessageTypes.RESPONSE:
                    if response.get("status") == "completed":
                        print(json.dumps(response.get("data"), ensure_ascii=False, indent=2))
                        return

                case MessageTypes.EVENT:
                    print(response.get("data"))

                case MessageTypes.ERROR:
                    raise RuntimeError(response.get("message", "Task cancel failed"))


async def workflow_list(args: argparse.Namespace) -> None:
    request = {
        "request_id": str(uuid.uuid4()),
        "actor": Actors.WORKFLOW,
        "action": Actions.LIST,
        "root": str(args.root.resolve()),
        "args": {},
    }

    async with IPChannel(args.socket_path) as channel:
        await channel.send(request)

        while True:
            response = await channel.receive()

            if response["request_id"] != request["request_id"]:
                continue

            match response["type"]:
                case MessageTypes.RESPONSE:
                    if response.get("status") == "completed":
                        print(json.dumps(response.get("data"), ensure_ascii=False, indent=2))
                        return

                case MessageTypes.EVENT:
                    print(response.get("data"))

                case MessageTypes.ERROR:
                    raise RuntimeError(response.get("message", "Workflow list failed"))


async def workflow_run(args: argparse.Namespace) -> None:
    request = {
        "request_id": str(uuid.uuid4()),
        "actor": Actors.WORKFLOW,
        "action": Actions.RUN,
        "root": str(args.root.resolve()),
        "args": {"workflow_id": args.workflow_id},
    }

    async with IPChannel(args.socket_path) as channel:
        await channel.send(request)

        while True:
            response = await channel.receive()

            if response["request_id"] != request["request_id"]:
                continue

            match response["type"]:
                case MessageTypes.RESPONSE:
                    if response.get("status") == "completed":
                        print(json.dumps(response.get("data"), ensure_ascii=False, indent=2))
                        return

                case MessageTypes.EVENT:
                    print(response.get("data"))

                case MessageTypes.ERROR:
                    raise RuntimeError(response.get("message", "Workflow run failed"))


async def workflow_cancel(args: argparse.Namespace) -> None:
    request = {
        "request_id": str(uuid.uuid4()),
        "actor": Actors.WORKFLOW,
        "action": Actions.CANCEL,
        "root": str(args.root.resolve()),
        "args": {"workflow_id": args.workflow_id},
    }

    async with IPChannel(args.socket_path) as channel:
        await channel.send(request)

        while True:
            response = await channel.receive()

            if response["request_id"] != request["request_id"]:
                continue

            match response["type"]:
                case MessageTypes.RESPONSE:
                    if response.get("status") == "completed":
                        print(json.dumps(response.get("data"), ensure_ascii=False, indent=2))
                        return

                case MessageTypes.EVENT:
                    print(response.get("data"))

                case MessageTypes.ERROR:
                    raise RuntimeError(response.get("message", "Workflow cancel failed"))


async def build_task(args: argparse.Namespace) -> None:
    async with IPChannel(args.socket_path) as channel:
        while True:
            print()
            print(f"Task builder: {args.task_id}")
            print("1. Show state")
            print("2. Send message")
            print("3. Add item")
            print("4. Select item")
            print("5. Approve item")
            print("6. Approve section")
            print("7. Delete item")
            print("8. Save")
            print("0. Exit")

            choice = input("Choose action: ").strip()

            if choice == "0":
                return

            request_args = {"task_id": args.task_id}

            match choice:
                case "1":
                    action = Actions.GET_STATE

                case "2":
                    action = Actions.MESSAGE
                    request_args["section"] = input("Section: ").strip()
                    request_args["message"] = input("Message: ").strip()

                case "3":
                    action = Actions.ADD_ITEM
                    request_args["section"] = input("Section: ").strip()
                    request_args["item"] = json.loads(input("Item JSON: "))

                case "4":
                    action = Actions.SELECT_ITEM
                    request_args["section"] = input("Section: ").strip()
                    request_args["item_id"] = input("Item ID: ").strip()

                case "5":
                    action = Actions.APPROVE_ITEM
                    request_args["section"] = input("Section: ").strip()
                    request_args["item_id"] = input("Item ID: ").strip()

                case "6":
                    action = Actions.APPROVE_SECTION
                    request_args["section"] = input("Section: ").strip()

                case "7":
                    action = Actions.DELETE_ITEM
                    request_args["section"] = input("Section: ").strip()
                    request_args["item_id"] = input("Item ID: ").strip()

                case "8":
                    action = Actions.SAVE
                    request_args["data"] = json.loads(input("Task data JSON: "))

                case _:
                    print("Unknown action")
                    continue

            request = {
                "request_id": str(uuid.uuid4()),
                "actor": Actors.BUILDER,
                "action": action,
                "root": str(args.root.resolve()),
                "args": request_args,
            }

            await channel.send(request)

            while True:
                response = await channel.receive()

                if response["request_id"] != request["request_id"]:
                    continue

                match response["type"]:
                    case MessageTypes.RESPONSE:
                        if response.get("status") == "completed":
                            print(
                                json.dumps(
                                    response.get("data"),
                                    ensure_ascii=False,
                                    indent=2,
                                )
                            )
                            break

                    case MessageTypes.EVENT:
                        print(response.get("data"))

                    case MessageTypes.ERROR:
                        raise RuntimeError(response.get("message", "Task builder action failed"))

            if action == Actions.SAVE:
                return


async def run_cli_command(args: argparse.Namespace) -> None:
    match args.command:
        case CLICommands.INFO:
            await info(args)

        case CLICommands.INIT:
            await init(args)

        case CLICommands.TASK:
            match args.action:
                case CLIActions.LIST:
                    await task_list(args)

                case CLIActions.RUN:
                    await task_run(args)

                case CLIActions.CANCEL:
                    await task_cancel(args)

        case CLICommands.WORKFLOW:
            match args.action:
                case CLIActions.LIST:
                    await workflow_list(args)

                case CLIActions.RUN:
                    await workflow_run(args)

                case CLIActions.CANCEL:
                    await workflow_cancel(args)

        case CLICommands.BUILD:
            await build_task(args)

        case _:
            raise ValueError(f"Unknown command: {args.command}")
