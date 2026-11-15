from __future__ import annotations

import argparse
import asyncio
import errno
import signal
import socket
from pathlib import Path

from internal.execution.manager import ExecutionManager
from internal.factories import (
    SpecificationAddNodeFactory,
    SpecificationApproveLeafFactory,
    SpecificationDeleteNodeFactory,
    SpecificationGetNodeFactory,
    SpecificationGetStateFactory,
    SpecificationPreviewFactory,
    SpecificationSaveFactory,
    SpecificationSelectNodeFactory,
    SpecificationSendMessageFactory,
    SpecificationUpdateLeafFactory,
    SystemCheckFactory,
    TaskRunFactory,
    WorkflowRunFactory,
)
from internal.ipc import IPCRegistry, IPCServer
from internal.models import (
    Actors,
    SpecificationActions,
    SystemActions,
    TaskActions,
    WorkflowActions,
)


def parse_server_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--socket-path",
        type=Path,
        default=Path.cwd() / ".sddma.sock",
    )
    parser.add_argument(
        "--max-concurrent-requests",
        type=int,
        default=16,
    )

    return parser.parse_args()


async def run_server(
    socket_path: Path,
    max_concurrent_requests: int,
) -> None:
    if max_concurrent_requests < 1:
        raise ValueError("max_concurrent_requests must be greater than zero")

    socket_path = socket_path.resolve()
    socket_path.parent.mkdir(parents=True, exist_ok=True)

    loop = asyncio.get_running_loop()
    shutdown_event = asyncio.Event()
    semaphore = asyncio.Semaphore(max_concurrent_requests)

    registry = IPCRegistry()
    execution_manager = ExecutionManager()

    registry.register(
        Actors.SYSTEM,
        SystemActions.CHECK,
        SystemCheckFactory(),
    )
    registry.register(
        Actors.TASK,
        TaskActions.RUN,
        TaskRunFactory(),
    )
    registry.register(
        Actors.WORKFLOW,
        WorkflowActions.RUN,
        WorkflowRunFactory(),
    )
    registry.register(
        Actors.SPECIFICATION,
        SpecificationActions.GET_STATE,
        SpecificationGetStateFactory(),
    )
    registry.register(
        Actors.SPECIFICATION,
        SpecificationActions.SELECT_NODE,
        SpecificationSelectNodeFactory(),
    )
    registry.register(
        Actors.SPECIFICATION,
        SpecificationActions.GET_NODE,
        SpecificationGetNodeFactory(),
    )
    registry.register(
        Actors.SPECIFICATION,
        SpecificationActions.ADD_NODE,
        SpecificationAddNodeFactory(),
    )
    registry.register(
        Actors.SPECIFICATION,
        SpecificationActions.DELETE_NODE,
        SpecificationDeleteNodeFactory(),
    )
    registry.register(
        Actors.SPECIFICATION,
        SpecificationActions.UPDATE_LEAF,
        SpecificationUpdateLeafFactory(),
    )
    registry.register(
        Actors.SPECIFICATION,
        SpecificationActions.APPROVE_LEAF,
        SpecificationApproveLeafFactory(),
    )
    registry.register(
        Actors.SPECIFICATION,
        SpecificationActions.SEND_MESSAGE,
        SpecificationSendMessageFactory(),
    )
    registry.register(
        Actors.SPECIFICATION,
        SpecificationActions.PREVIEW,
        SpecificationPreviewFactory(),
    )
    registry.register(
        Actors.SPECIFICATION,
        SpecificationActions.SAVE,
        SpecificationSaveFactory(),
    )

    loop.add_signal_handler(signal.SIGINT, shutdown_event.set)
    loop.add_signal_handler(signal.SIGTERM, shutdown_event.set)

    server_socket = socket.socket(
        socket.AF_UNIX,
        socket.SOCK_STREAM,
    )
    socket_created = False

    try:
        if socket_path.exists():
            probe_socket = socket.socket(
                socket.AF_UNIX,
                socket.SOCK_STREAM,
            )

            try:
                result = probe_socket.connect_ex(str(socket_path))
            finally:
                probe_socket.close()

            if result == errno.ECONNREFUSED:
                socket_path.unlink()
            else:
                raise RuntimeError(
                    f"IPC socket is already in use: {socket_path}",
                )

        server_socket.bind(str(socket_path))
        socket_created = True

        server_socket.listen()
        server_socket.setblocking(False)

        server = IPCServer(
            loop=loop,
            server_socket=server_socket,
            registry=registry,
            execution_manager=execution_manager,
            shutdown_event=shutdown_event,
            semaphore=semaphore,
        )

        await server.run()

    finally:
        server_socket.close()

        if socket_created:
            socket_path.unlink(missing_ok=True)

        loop.remove_signal_handler(signal.SIGINT)
        loop.remove_signal_handler(signal.SIGTERM)
