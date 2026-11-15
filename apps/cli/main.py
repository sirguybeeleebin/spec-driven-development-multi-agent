
from __future__ import annotations

import argparse
import asyncio
import json
import shutil
from pathlib import Path

import yaml

from clients import (
    ExecutionCancelClient,
    ExecutionListClient,
    SystemCheckClient,
    SystemDesignAddComponentClient,
    SystemDesignApproveComponentClient,
    SystemDesignDeleteComponentClient,
    SystemDesignGetComponentClient,
    SystemDesignGetParentComponentClient,
    SystemDesignGetStateClient,
    SystemDesignPreviewClient,
    SystemDesignSaveClient,
    SystemDesignSendMessageClient,
    SystemDesignUpdateComponentClient,
    TaskAddClient,
    TaskGraphRunClient,
    TaskRunClient,
)
from configurator import Configurator
from constructor import Constructor
from ipc import IPCChannel, IPCClient
from models import (
    CLICommands,
    ExecutionActions,
    SystemActions,
    SystemDesigners,
    TaskActions,
    TaskGraphActions,
)
from tui import BuilderApp

PROJECT_DIR = Path(__file__).resolve().parents[2]
CONFIGS_DIR = PROJECT_DIR / "configs"
DESIGNER_CONFIGS_DIR = CONFIGS_DIR / "tui"


def parse_cli_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="sddma")

    subparsers = parser.add_subparsers(
        dest="command_name",
        required=True,
    )

    init_parser = subparsers.add_parser("init")
    init_parser.set_defaults(command="init")

    info_parser = subparsers.add_parser(CLICommands.INFO.value)
    info_parser.set_defaults(command=CLICommands.INFO)

    design_parser = subparsers.add_parser(CLICommands.SYSTEM_DESIGN.value)
    design_parser.set_defaults(command=CLICommands.SYSTEM_DESIGN)

    design_subparsers = design_parser.add_subparsers(
        dest="design_type",
        required=True,
    )

    design_task_parser = design_subparsers.add_parser(
        SystemDesigners.TASK.value,
    )
    design_task_parser.set_defaults(design_type=SystemDesigners.TASK)
    design_task_parser.add_argument("specification_id")

    design_system_parser = design_subparsers.add_parser(
        SystemDesigners.SYSTEM.value,
    )
    design_system_parser.set_defaults(design_type=SystemDesigners.SYSTEM)
    design_system_parser.add_argument("system_id")

    system_parser = subparsers.add_parser(CLICommands.SYSTEM.value)
    system_parser.set_defaults(command=CLICommands.SYSTEM)

    system_subparsers = system_parser.add_subparsers(
        dest="operation_name",
        required=True,
    )

    system_check_parser = system_subparsers.add_parser(
        SystemActions.CHECK.value,
    )
    system_check_parser.set_defaults(operation=SystemActions.CHECK)

    task_parser = subparsers.add_parser(CLICommands.TASK.value)
    task_parser.set_defaults(command=CLICommands.TASK)

    task_subparsers = task_parser.add_subparsers(
        dest="operation_name",
        required=True,
    )

    task_add_parser = task_subparsers.add_parser(TaskActions.ADD.value)
    task_add_parser.set_defaults(operation=TaskActions.ADD)
    task_add_parser.add_argument("specification_id")

    task_run_parser = task_subparsers.add_parser(TaskActions.RUN.value)
    task_run_parser.set_defaults(operation=TaskActions.RUN)
    task_run_parser.add_argument("task_id")

    task_graph_parser = subparsers.add_parser(CLICommands.TASK_GRAPH.value)
    task_graph_parser.set_defaults(command=CLICommands.TASK_GRAPH)

    task_graph_subparsers = task_graph_parser.add_subparsers(
        dest="operation_name",
        required=True,
    )

    task_graph_run_parser = task_graph_subparsers.add_parser(
        TaskGraphActions.RUN.value,
    )
    task_graph_run_parser.set_defaults(operation=TaskGraphActions.RUN)
    task_graph_run_parser.add_argument("task_graph_id")

    execution_parser = subparsers.add_parser(CLICommands.EXECUTION.value)
    execution_parser.set_defaults(command=CLICommands.EXECUTION)

    execution_subparsers = execution_parser.add_subparsers(
        dest="operation_name",
        required=True,
    )

    execution_list_parser = execution_subparsers.add_parser(
        ExecutionActions.LIST.value,
    )
    execution_list_parser.set_defaults(operation=ExecutionActions.LIST)

    execution_cancel_parser = execution_subparsers.add_parser(
        ExecutionActions.CANCEL.value,
    )
    execution_cancel_parser.set_defaults(operation=ExecutionActions.CANCEL)
    execution_cancel_parser.add_argument("execution_id")

    return parser.parse_args()


async def info() -> None:
    commands = [
        ("info", "Show available commands", "sddma info"),
        ("init", "Initialize project", "sddma init"),
        (
            "system_design task <specification_id>",
            "Open task specification designer",
            "sddma system_design task specification-1",
        ),
        (
            "system_design system <system_id>",
            "Open system specification designer",
            "sddma system_design system system-1",
        ),
        ("system check", "Check system status", "sddma system check"),
        (
            "task add <specification_id>",
            "Create a task from a specification",
            "sddma task add specification-1",
        ),
        (
            "task run <task_id>",
            "Execute a task",
            "sddma task run task-1",
        ),
        (
            "task_graph run <task_graph_id>",
            "Execute a task graph",
            "sddma task_graph run task-graph-1",
        ),
        (
            "execution list",
            "List executions",
            "sddma execution list",
        ),
        (
            "execution cancel <execution_id>",
            "Cancel an execution",
            "sddma execution cancel execution-1",
        ),
    ]

    headers = ("№", "Command", "Description", "Example")
    rows = [
        (str(index), command, description, example)
        for index, (command, description, example) in enumerate(commands, start=1)
    ]

    widths = [max(len(headers[index]), *(len(row[index]) for row in rows)) for index in range(len(headers))]

    table = [
        " | ".join(value.ljust(widths[index]) for index, value in enumerate(headers)),
        "-+-".join("-" * width for width in widths),
        *[" | ".join(value.ljust(widths[index]) for index, value in enumerate(row)) for row in rows],
    ]

    print("\n".join(table), flush=True)


def init() -> None:
    root = Path.cwd().resolve()
    metadata_dir = root / ".sddma"

    if metadata_dir.exists():
        raise FileExistsError(
            f"SDDMA is already initialized in {root}",
        )

    shutil.copy2(
        CONFIGS_DIR / "CONSTITUTION.md",
        root / "CONSTITUTION.md",
    )

    shutil.copy2(
        CONFIGS_DIR / "CONFIG.yaml",
        root / "CONFIG.yaml",
    )

    shutil.copytree(
        PROJECT_DIR / "skills",
        root / "skills",
    )

    (root / "tasks").mkdir()
    (root / "task_graphs").mkdir()
    (root / "systems").mkdir()
    (root / "data").mkdir()

    metadata_dir.mkdir()

    config = {
        "root": str(root),
        "socket_path": str(metadata_dir / "server.sock"),
    }

    with (metadata_dir / "config.yaml").open(
        "w",
        encoding="utf-8",
    ) as file:
        yaml.safe_dump(
            config,
            file,
            sort_keys=False,
        )

    print(f"Initialized SDDMA in {root}", flush=True)


async def system_check(args: argparse.Namespace) -> None:
    config_path = Path.cwd() / ".sddma" / "config.yaml"

    with config_path.open(encoding="utf-8") as file:
        config = yaml.safe_load(file)

    async with IPCChannel(
        loop=asyncio.get_running_loop(),
        socket_path=Path(config["socket_path"]),
    ) as channel:
        client = SystemCheckClient(
            IPCClient(
                channel=channel,
                root=Path(config["root"]),
            ),
        )

        async for message in client.execute():
            print(json.dumps(message, ensure_ascii=False), flush=True)


async def design_task(args: argparse.Namespace) -> None:
    config_path = Path.cwd() / ".sddma" / "config.yaml"

    with config_path.open(encoding="utf-8") as file:
        project_config = yaml.safe_load(file)

    designer_config_path = DESIGNER_CONFIGS_DIR / "task_designer.yaml"

    with designer_config_path.open(encoding="utf-8") as file:
        designer_config = yaml.safe_load(file)

    async with IPCChannel(
        loop=asyncio.get_running_loop(),
        socket_path=Path(project_config["socket_path"]),
    ) as channel:
        client = IPCClient(
            channel=channel,
            root=Path(project_config["root"]),
        )

        constructor = Constructor(
            specification_id=args.specification_id,
            get_state_client=SystemDesignGetStateClient(client),
            get_component_client=SystemDesignGetComponentClient(client),
            get_parent_component_client=SystemDesignGetParentComponentClient(client),
            add_component_client=SystemDesignAddComponentClient(client),
            delete_component_client=SystemDesignDeleteComponentClient(client),
            update_component_client=SystemDesignUpdateComponentClient(client),
            approve_component_client=SystemDesignApproveComponentClient(client),
            send_message_client=SystemDesignSendMessageClient(client),
            preview_client=SystemDesignPreviewClient(client),
            save_client=SystemDesignSaveClient(client),
        )

        app = BuilderApp(
            configurator=Configurator(designer_config),
            constructor=constructor,
        )

        await app.run_async()


async def design_system(args: argparse.Namespace) -> None:
    config_path = Path.cwd() / ".sddma" / "config.yaml"

    with config_path.open(encoding="utf-8") as file:
        project_config = yaml.safe_load(file)

    designer_config_path = DESIGNER_CONFIGS_DIR / "system_designer.yaml"

    with designer_config_path.open(encoding="utf-8") as file:
        designer_config = yaml.safe_load(file)

    async with IPCChannel(
        loop=asyncio.get_running_loop(),
        socket_path=Path(project_config["socket_path"]),
    ) as channel:
        client = IPCClient(
            channel=channel,
            root=Path(project_config["root"]),
        )

        constructor = Constructor(
            specification_id=args.system_id,
            get_state_client=SystemDesignGetStateClient(client),
            get_component_client=SystemDesignGetComponentClient(client),
            get_parent_component_client=SystemDesignGetParentComponentClient(client),
            add_component_client=SystemDesignAddComponentClient(client),
            delete_component_client=SystemDesignDeleteComponentClient(client),
            update_component_client=SystemDesignUpdateComponentClient(client),
            approve_component_client=SystemDesignApproveComponentClient(client),
            send_message_client=SystemDesignSendMessageClient(client),
            preview_client=SystemDesignPreviewClient(client),
            save_client=SystemDesignSaveClient(client),
        )

        app = BuilderApp(
            configurator=Configurator(designer_config),
            constructor=constructor,
        )

        await app.run_async()


async def task_add(args: argparse.Namespace) -> None:
    config_path = Path.cwd() / ".sddma" / "config.yaml"

    with config_path.open(encoding="utf-8") as file:
        config = yaml.safe_load(file)

    async with IPCChannel(
        loop=asyncio.get_running_loop(),
        socket_path=Path(config["socket_path"]),
    ) as channel:
        client = TaskAddClient(
            IPCClient(
                channel=channel,
                root=Path(config["root"]),
            ),
        )

        async for message in client.execute(args.specification_id):
            print(json.dumps(message, ensure_ascii=False), flush=True)


async def task_run(args: argparse.Namespace) -> None:
    config_path = Path.cwd() / ".sddma" / "config.yaml"

    with config_path.open(encoding="utf-8") as file:
        config = yaml.safe_load(file)

    async with IPCChannel(
        loop=asyncio.get_running_loop(),
        socket_path=Path(config["socket_path"]),
    ) as channel:
        client = TaskRunClient(
            IPCClient(
                channel=channel,
                root=Path(config["root"]),
            ),
        )

        async for message in client.execute(args.task_id):
            print(json.dumps(message, ensure_ascii=False), flush=True)


async def task_graph_run(args: argparse.Namespace) -> None:
    config_path = Path.cwd() / ".sddma" / "config.yaml"

    with config_path.open(encoding="utf-8") as file:
        config = yaml.safe_load(file)

    async with IPCChannel(
        loop=asyncio.get_running_loop(),
        socket_path=Path(config["socket_path"]),
    ) as channel:
        client = TaskGraphRunClient(
            IPCClient(
                channel=channel,
                root=Path(config["root"]),
            ),
        )

        async for message in client.execute(args.task_graph_id):
            print(json.dumps(message, ensure_ascii=False), flush=True)


async def execution_list(args: argparse.Namespace) -> None:
    config_path = Path.cwd() / ".sddma" / "config.yaml"

    with config_path.open(encoding="utf-8") as file:
        config = yaml.safe_load(file)

    async with IPCChannel(
        loop=asyncio.get_running_loop(),
        socket_path=Path(config["socket_path"]),
    ) as channel:
        client = ExecutionListClient(
            IPCClient(
                channel=channel,
                root=Path(config["root"]),
            ),
        )

        async for message in client.execute():
            print(json.dumps(message, ensure_ascii=False), flush=True)


async def execution_cancel(args: argparse.Namespace) -> None:
    config_path = Path.cwd() / ".sddma" / "config.yaml"

    with config_path.open(encoding="utf-8") as file:
        config = yaml.safe_load(file)

    async with IPCChannel(
        loop=asyncio.get_running_loop(),
        socket_path=Path(config["socket_path"]),
    ) as channel:
        client = ExecutionCancelClient(
            IPCClient(
                channel=channel,
                root=Path(config["root"]),
            ),
        )

        async for message in client.execute(args.execution_id):
            print(json.dumps(message, ensure_ascii=False), flush=True)


async def run_cli_command(args: argparse.Namespace) -> None:
    match args.command:
        case "init":
            init()

        case CLICommands.INFO:
            await info()

        case CLICommands.SYSTEM_DESIGN:
            match args.design_type:
                case SystemDesigners.TASK:
                    await design_task(args)

                case SystemDesigners.SYSTEM:
                    await design_system(args)

        case CLICommands.SYSTEM:
            match args.operation:
                case SystemActions.CHECK:
                    await system_check(args)

        case CLICommands.TASK:
            match args.operation:
                case TaskActions.ADD:
                    await task_add(args)

                case TaskActions.RUN:
                    await task_run(args)

        case CLICommands.TASK_GRAPH:
            match args.operation:
                case TaskGraphActions.RUN:
                    await task_graph_run(args)

        case CLICommands.EXECUTION:
            match args.operation:
                case ExecutionActions.LIST:
                    await execution_list(args)

                case ExecutionActions.CANCEL:
                    await execution_cancel(args)


def main() -> None:
    args = parse_cli_args()
    asyncio.run(run_cli_command(args))


if __name__ == "__main__":
    main()
