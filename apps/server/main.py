from __future__ import annotations

import argparse
import asyncio
import errno
import signal
import socket
from pathlib import Path

from execution import ExecutionManager
from factories import (
    make_pipeline_run_command,
    make_system_check_command,
    make_system_design_add_component_command,
    make_system_design_approve_component_command,
    make_system_design_delete_component_command,
    make_system_design_get_component_command,
    make_system_design_get_parent_component_command,
    make_system_design_get_state_command,
    make_system_design_preview_command,
    make_system_design_save_command,
    make_system_design_send_message_command,
    make_system_design_update_component_command,
    make_task_add_command,
    make_task_run_command,
)
from ipc import IPCRegistry, IPCServer
from models import (
    Actors,
    ServerCommands,
    SystemActions,
    SystemDesignActions,
    TaskActions,
    TaskGraphActions,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="sddma-server")
    subparsers = parser.add_subparsers(dest="command", required=True)

    run_parser = subparsers.add_parser(ServerCommands.RUN.value)
    run_parser.add_argument("--socket-path", type=Path, required=True)
    run_parser.add_argument("--max-concurrent-requests", type=int, required=True)

    args = parser.parse_args()
    args.command = ServerCommands(args.command)

    return args


async def run(
    socket_path: Path,
    max_concurrent_requests: int,
) -> None:
    socket_path = socket_path.resolve()

    registry = IPCRegistry()

    registry.register(
        Actors.SYSTEM,
        SystemActions.CHECK,
        make_system_check_command,
    )

    registry.register(
        Actors.SYSTEM_DESIGNER,
        SystemDesignActions.GET_STATE,
        make_system_design_get_state_command,
    )
    registry.register(
        Actors.SYSTEM_DESIGNER,
        SystemDesignActions.GET_COMPONENT,
        make_system_design_get_component_command,
    )
    registry.register(
        Actors.SYSTEM_DESIGNER,
        SystemDesignActions.GET_PARENT_COMPONENT,
        make_system_design_get_parent_component_command,
    )
    registry.register(
        Actors.SYSTEM_DESIGNER,
        SystemDesignActions.ADD_COMPONENT,
        make_system_design_add_component_command,
    )
    registry.register(
        Actors.SYSTEM_DESIGNER,
        SystemDesignActions.DELETE_COMPONENT,
        make_system_design_delete_component_command,
    )
    registry.register(
        Actors.SYSTEM_DESIGNER,
        SystemDesignActions.UPDATE_COMPONENT,
        make_system_design_update_component_command,
    )
    registry.register(
        Actors.SYSTEM_DESIGNER,
        SystemDesignActions.APPROVE_COMPONENT,
        make_system_design_approve_component_command,
    )
    registry.register(
        Actors.SYSTEM_DESIGNER,
        SystemDesignActions.SEND_MESSAGE,
        make_system_design_send_message_command,
    )
    registry.register(
        Actors.SYSTEM_DESIGNER,
        SystemDesignActions.PREVIEW,
        make_system_design_preview_command,
    )
    registry.register(
        Actors.SYSTEM_DESIGNER,
        SystemDesignActions.SAVE,
        make_system_design_save_command,
    )

    registry.register(
        Actors.TASK,
        TaskActions.ADD,
        make_task_add_command,
    )
    registry.register(
        Actors.TASK,
        TaskActions.RUN,
        make_task_run_command,
    )

    registry.register(
        Actors.WORKFLOW,
        TaskGraphActions.RUN,
        make_pipeline_run_command,
    )

    socket_path.parent.mkdir(parents=True, exist_ok=True)
    server_socket = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)

    if socket_path.exists():
        probe_socket = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)

        try:
            result = probe_socket.connect_ex(str(socket_path))
        finally:
            probe_socket.close()

        if result == errno.ECONNREFUSED:
            socket_path.unlink()
        else:
            server_socket.close()
            raise RuntimeError(f"IPC socket is already in use: {socket_path}")

    try:
        server_socket.bind(str(socket_path))
        server_socket.listen()
        server_socket.setblocking(False)
    except BaseException:
        server_socket.close()
        raise

    loop = asyncio.get_running_loop()
    shutdown_event = asyncio.Event()
    semaphore = asyncio.Semaphore(max_concurrent_requests)

    loop.add_signal_handler(signal.SIGINT, shutdown_event.set)
    loop.add_signal_handler(signal.SIGTERM, shutdown_event.set)

    server = IPCServer(
        loop=loop,
        server_socket=server_socket,
        registry=registry,
        execution_manager=ExecutionManager(),
        shutdown_event=shutdown_event,
        semaphore=semaphore,
    )

    try:
        await server.run()
    finally:
        server_socket.close()
        socket_path.unlink(missing_ok=True)
        loop.remove_signal_handler(signal.SIGINT)
        loop.remove_signal_handler(signal.SIGTERM)


def main() -> None:
    args = parse_args()

    match args.command:
        case ServerCommands.RUN:
            asyncio.run(
                run(
                    socket_path=args.socket_path,
                    max_concurrent_requests=args.max_concurrent_requests,
                ),
            )


if __name__ == "__main__":
    main()
