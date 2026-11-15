from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path

from internal.ipc import IPCClient
from internal.models import Actions, Actors, TaskResponseTypes


def parse_cli_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--root",
        type=Path,
        default=Path.cwd(),
    )
    parser.add_argument(
        "--command-socket-path",
        type=Path,
        default=Path.cwd() / ".sddma.command.sock",
    )

    commands = parser.add_subparsers(
        dest="command",
        required=True,
    )

    commands.add_parser("info")
    commands.add_parser("init")

    task_parser = commands.add_parser("task")
    task_commands = task_parser.add_subparsers(
        dest="action",
        required=True,
    )

    task_commands.add_parser("list")

    run_task_parser = task_commands.add_parser("run")
    run_task_parser.add_argument("task_id")

    cancel_task_parser = task_commands.add_parser("cancel")
    cancel_task_parser.add_argument("execution_id")

    workflow_parser = commands.add_parser("workflow")
    workflow_commands = workflow_parser.add_subparsers(
        dest="action",
        required=True,
    )

    workflow_commands.add_parser("list")

    run_workflow_parser = workflow_commands.add_parser("run")
    run_workflow_parser.add_argument("workflow_id")

    cancel_workflow_parser = workflow_commands.add_parser("cancel")
    cancel_workflow_parser.add_argument("execution_id")

    build_parser = commands.add_parser("build")
    build_parser.add_argument("task_id")

    return parser.parse_args()


async def info() -> None:
    rows: list[dict] = [
        {
            "№": 1,
            "Command": "info",
            "Example": "sddma info",
        },
        {
            "№": 2,
            "Command": "init",
            "Example": "sddma init",
        },
        {
            "№": 3,
            "Command": "task list",
            "Example": "sddma task list",
        },
        {
            "№": 4,
            "Command": "task run <task_id>",
            "Example": "sddma task run 001_example",
        },
        {
            "№": 5,
            "Command": "task cancel <execution_id>",
            "Example": "sddma task cancel <execution_id>",
        },
        {
            "№": 6,
            "Command": "workflow list",
            "Example": "sddma workflow list",
        },
        {
            "№": 7,
            "Command": "workflow run <workflow_id>",
            "Example": "sddma workflow run 001_example",
        },
        {
            "№": 8,
            "Command": "workflow cancel <execution_id>",
            "Example": "sddma workflow cancel <execution_id>",
        },
        {
            "№": 9,
            "Command": "build <task_id>",
            "Example": "sddma build 001_example",
        },
    ]

    headers = ("№", "Command", "Example")
    widths = [
        max(
            len(header),
            *(len(str(row[header])) for row in rows),
        )
        for header in headers
    ]

    separator = "+".join("-" * (width + 2) for width in widths)

    print("SDDMA - Specification Driven Development Multi Agent")
    print(separator)
    print(
        "|".join(f" {header:<{width}} " for header, width in zip(headers, widths, strict=True)),
    )
    print(separator)

    for row in rows:
        print(
            "|".join(f" {str(row[header]):<{width}} " for header, width in zip(headers, widths, strict=True)),
        )

    print(separator)


async def init(root: Path) -> None:
    await asyncio.to_thread(
        root.mkdir,
        parents=True,
        exist_ok=True,
    )

    for filename in ("AGENT.md", "AGENT.yaml"):
        path = root / filename

        if not await asyncio.to_thread(path.exists):
            await asyncio.to_thread(
                path.write_text,
                "",
                encoding="utf-8",
            )

    for directory in ("tasks", "workflows", "skills", "data"):
        await asyncio.to_thread(
            (root / directory).mkdir,
            parents=True,
            exist_ok=True,
        )

    print(f"Project initialized: {root}")


async def send_request(
    client: IPCClient,
    actor: Actors,
    action: Actions,
    args: dict,
) -> dict:
    await client.send(
        {
            "actor": actor.value,
            "action": action.value,
            "args": [
                {
                    "key": key,
                    "value": value,
                }
                for key, value in args.items()
            ],
        },
    )

    while True:
        response = await client.receive()

        match response["type"]:
            case TaskResponseTypes.LOG:
                print(response["data"]["message"], flush=True)

            case TaskResponseTypes.ERROR:
                raise RuntimeError(response["error"])

            case TaskResponseTypes.RESULT:
                return response["data"]

            case response_type:
                raise ValueError(
                    f"Unknown response type: {response_type}",
                )


async def list_tasks(
    command_socket_path: Path,
) -> None:
    async with IPCClient(str(command_socket_path)) as client:
        result = await send_request(
            client,
            Actors.TASK,
            Actions.LIST,
            {},
        )

        print(json.dumps(result, indent=2, ensure_ascii=False))


async def run_task(
    root: Path,
    task_id: str,
    command_socket_path: Path,
) -> None:
    async with IPCClient(str(command_socket_path)) as client:
        result = await send_request(
            client,
            Actors.TASK,
            Actions.RUN,
            {
                "root": str(root),
                "task_id": task_id,
            },
        )

        print(result)


async def cancel_task(
    execution_id: str,
    command_socket_path: Path,
) -> None:
    async with IPCClient(str(command_socket_path)) as client:
        result = await send_request(
            client,
            Actors.TASK,
            Actions.CANCEL,
            {
                "execution_id": execution_id,
            },
        )

        print(json.dumps(result, indent=2, ensure_ascii=False))


async def list_workflows(
    command_socket_path: Path,
) -> None:
    async with IPCClient(str(command_socket_path)) as client:
        result = await send_request(
            client,
            Actors.WORKFLOW,
            Actions.LIST,
            {},
        )

        print(json.dumps(result, indent=2, ensure_ascii=False))


async def run_workflow(
    root: Path,
    workflow_id: str,
    command_socket_path: Path,
) -> None:
    async with IPCClient(str(command_socket_path)) as client:
        result = await send_request(
            client,
            Actors.WORKFLOW,
            Actions.RUN,
            {
                "root": str(root),
                "workflow_id": workflow_id,
            },
        )

        print(result)


async def cancel_workflow(
    execution_id: str,
    command_socket_path: Path,
) -> None:
    async with IPCClient(str(command_socket_path)) as client:
        result = await send_request(
            client,
            Actors.WORKFLOW,
            Actions.CANCEL,
            {
                "execution_id": execution_id,
            },
        )

        print(json.dumps(result, indent=2, ensure_ascii=False))


async def build_task(
    root: Path,
    task_id: str,
    command_socket_path: Path,
) -> None:
    actions = {
        "1": Actions.ADD_ITEM,
        "2": Actions.MESSAGE,
        "3": Actions.SELECT_ITEM,
        "4": Actions.APPROVE_ITEM,
        "5": Actions.APPROVE_SECTION,
        "6": Actions.BUILD,
        "7": Actions.PREVIEW,
        "8": Actions.SAVE,
    }

    async with IPCClient(str(command_socket_path)) as client:
        while True:
            state = await send_request(
                client,
                Actors.BUILDER,
                Actions.GET_STATE,
                {
                    "root": str(root),
                    "task_id": task_id,
                },
            )

            print("\nCurrent task state:")
            print(json.dumps(state, indent=2, ensure_ascii=False))

            sections = list(state["sections"])

            if not sections:
                print("No sections available.")
                return

            print("\nAvailable sections:")

            for index, section in enumerate(sections, start=1):
                print(f"{index}. {section}")

            section_input = await asyncio.to_thread(
                input,
                "\nSelect section (number or 0 to exit): ",
            )
            section_input = section_input.strip()

            if not section_input.isdigit():
                print("Invalid section selection.")
                continue

            section_index = int(section_input)

            if section_index == 0:
                return

            if not 1 <= section_index <= len(sections):
                print("Invalid section selection.")
                continue

            section = sections[section_index - 1]

            print(f"\nSelected section: {section}")
            print("\nAvailable actions:")

            for number, action in actions.items():
                print(f"{number}. {action.name}")

            print("0. EXIT")

            action_input = await asyncio.to_thread(
                input,
                "\nSelect action: ",
            )
            action_input = action_input.strip()

            if action_input == "0":
                return

            action = actions.get(action_input)

            if action is None:
                print("Invalid action selection.")
                continue

            args = {
                "root": str(root),
                "task_id": task_id,
            }

            match action:
                case Actions.ADD_ITEM | Actions.MESSAGE | Actions.SELECT_ITEM | Actions.APPROVE_ITEM:
                    args["section"] = section

                    subsection_id = await asyncio.to_thread(
                        input,
                        "Subsection ID: ",
                    )
                    args["subsection_id"] = subsection_id.strip()

                case Actions.APPROVE_SECTION:
                    args["section"] = section

            if action == Actions.MESSAGE:
                message_text = await asyncio.to_thread(
                    input,
                    "Message: ",
                )
                args["message"] = message_text

            result = await send_request(
                client,
                Actors.BUILDER,
                action,
                args,
            )

            match action:
                case Actions.BUILD:
                    print(result["content"])
                    print(f"\nTask built: {task_id}")
                    return

                case Actions.PREVIEW:
                    print("\nTask preview:")
                    print(result["content"])

                case Actions.SAVE:
                    print("\nTask saved:")
                    print(json.dumps(result, indent=2, ensure_ascii=False))

                case _:
                    print("\nServer response:")
                    print(json.dumps(result, indent=2, ensure_ascii=False))


async def run_cli_command(args: argparse.Namespace) -> None:
    match args.command:
        case "info":
            await info()

        case "init":
            await init(args.root)

        case "task":
            match args.action:
                case "list":
                    await list_tasks(args.command_socket_path)

                case "run":
                    await run_task(
                        args.root,
                        args.task_id,
                        args.command_socket_path,
                    )

                case "cancel":
                    await cancel_task(
                        args.execution_id,
                        args.command_socket_path,
                    )

        case "workflow":
            match args.action:
                case "list":
                    await list_workflows(args.command_socket_path)

                case "run":
                    await run_workflow(
                        args.root,
                        args.workflow_id,
                        args.command_socket_path,
                    )

                case "cancel":
                    await cancel_workflow(
                        args.execution_id,
                        args.command_socket_path,
                    )

        case "build":
            await build_task(
                args.root,
                args.task_id,
                args.command_socket_path,
            )
