from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path

from internal.builders.task import TaskBuilder
from internal.clients import (
    ExecutionCancelClient,
    ExecutionListClient,
    SpecificationAddNodeClient,
    SpecificationApproveLeafClient,
    SpecificationDeleteNodeClient,
    SpecificationGetNodeClient,
    SpecificationGetStateClient,
    SpecificationPreviewClient,
    SpecificationSaveClient,
    SpecificationSelectNodeClient,
    SpecificationSendMessageClient,
    SpecificationUpdateLeafClient,
    TaskRunClient,
    WorkflowRunClient,
)
from internal.ipc import IPCChannel, IPCClient
from internal.models import (
    CLICommands,
    ExecutionActions,
    TaskActions,
    WorkflowActions,
)


def parse_cli_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="sddma")

    parser.add_argument(
        "--root",
        type=Path,
        default=Path.cwd(),
    )
    parser.add_argument(
        "--socket-path",
        type=Path,
        default=Path.cwd() / ".sddma.sock",
    )

    subparsers = parser.add_subparsers(
        dest="command",
        required=True,
    )

    subparsers.add_parser(CLICommands.INFO)

    task_subparsers = subparsers.add_parser(
        CLICommands.TASK,
    ).add_subparsers(
        dest="operation",
        required=True,
    )

    task_subparsers.add_parser(
        TaskActions.BUILD,
    ).add_argument("task_id")

    task_subparsers.add_parser(
        TaskActions.RUN,
    ).add_argument("task_id")

    workflow_subparsers = subparsers.add_parser(
        CLICommands.WORKFLOW,
    ).add_subparsers(
        dest="operation",
        required=True,
    )

    workflow_subparsers.add_parser(
        WorkflowActions.RUN,
    ).add_argument("workflow_id")

    execution_subparsers = subparsers.add_parser(
        CLICommands.EXECUTION,
    ).add_subparsers(
        dest="operation",
        required=True,
    )

    execution_subparsers.add_parser(
        ExecutionActions.LIST,
    )

    execution_subparsers.add_parser(
        ExecutionActions.CANCEL,
    ).add_argument("execution_id")

    return parser.parse_args()


async def info() -> None:
    commands = [
        ("info", "sddma info"),
        ("task build", "sddma task build task-1"),
        ("task run", "sddma task run task-1"),
        ("workflow run", "sddma workflow run workflow-1"),
        ("execution list", "sddma execution list"),
        ("execution cancel", "sddma execution cancel execution-1"),
    ]

    headers = ("No.", "Command", "Example")

    rows = [
        (str(index), command, example)
        for index, (command, example) in enumerate(
            commands,
            start=1,
        )
    ]

    widths = [
        max(
            len(headers[index]),
            *(len(row[index]) for row in rows),
        )
        for index in range(len(headers))
    ]

    table = [
        " | ".join(value.ljust(widths[index]) for index, value in enumerate(headers)),
        "-+-".join("-" * width for width in widths),
        *[" | ".join(value.ljust(widths[index]) for index, value in enumerate(row)) for row in rows],
    ]

    print("\n".join(table), flush=True)


async def task_build(args: argparse.Namespace) -> None:
    async with IPCChannel(
        loop=asyncio.get_running_loop(),
        socket_path=args.socket_path,
    ) as channel:
        client = IPCClient(
            channel=channel,
            root=args.root,
        )

        app = TaskBuilder(
            task_id=args.task_id,
            get_state_client=SpecificationGetStateClient(client),
            get_node_client=SpecificationGetNodeClient(client),
            select_node_client=SpecificationSelectNodeClient(client),
            add_node_client=SpecificationAddNodeClient(client),
            delete_node_client=SpecificationDeleteNodeClient(client),
            update_leaf_client=SpecificationUpdateLeafClient(client),
            approve_leaf_client=SpecificationApproveLeafClient(client),
            send_message_client=SpecificationSendMessageClient(client),
            preview_client=SpecificationPreviewClient(client),
            save_client=SpecificationSaveClient(client),
        )

        await app.run_async()


async def task_run(args: argparse.Namespace) -> None:
    async with IPCChannel(
        loop=asyncio.get_running_loop(),
        socket_path=args.socket_path,
    ) as channel:
        client = TaskRunClient(
            IPCClient(channel=channel, root=args.root),
        )

        async for message in client.execute(args.task_id):
            print(
                json.dumps(message, ensure_ascii=False),
                flush=True,
            )


async def workflow_run(args: argparse.Namespace) -> None:
    async with IPCChannel(
        loop=asyncio.get_running_loop(),
        socket_path=args.socket_path,
    ) as channel:
        client = WorkflowRunClient(
            IPCClient(channel=channel, root=args.root),
        )

        async for message in client.execute(args.workflow_id):
            print(
                json.dumps(message, ensure_ascii=False),
                flush=True,
            )


async def execution_list(args: argparse.Namespace) -> None:
    async with IPCChannel(
        loop=asyncio.get_running_loop(),
        socket_path=args.socket_path,
    ) as channel:
        client = ExecutionListClient(
            IPCClient(channel=channel, root=args.root),
        )

        async for message in client.execute():
            print(
                json.dumps(message, ensure_ascii=False),
                flush=True,
            )


async def execution_cancel(args: argparse.Namespace) -> None:
    async with IPCChannel(
        loop=asyncio.get_running_loop(),
        socket_path=args.socket_path,
    ) as channel:
        client = ExecutionCancelClient(
            IPCClient(channel=channel, root=args.root),
        )

        async for message in client.execute(args.execution_id):
            print(
                json.dumps(message, ensure_ascii=False),
                flush=True,
            )


async def run_cli_command(args: argparse.Namespace) -> None:
    match args.command:
        case CLICommands.INFO:
            await info()

        case CLICommands.TASK:
            match args.operation:
                case TaskActions.BUILD:
                    await task_build(args)

                case TaskActions.RUN:
                    await task_run(args)

        case CLICommands.WORKFLOW:
            match args.operation:
                case WorkflowActions.RUN:
                    await workflow_run(args)

        case CLICommands.EXECUTION:
            match args.operation:
                case ExecutionActions.LIST:
                    await execution_list(args)

                case ExecutionActions.CANCEL:
                    await execution_cancel(args)
