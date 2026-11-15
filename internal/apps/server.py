from __future__ import annotations

import argparse
import asyncio
import signal
import socket
from pathlib import Path

from internal.factories import (
    BuilderAddItemFactory,
    BuilderApproveItemFactory,
    BuilderApproveSectionFactory,
    BuilderDeleteItemFactory,
    BuilderGetStateFactory,
    BuilderMessageFactory,
    BuilderSaveFactory,
    BuilderSelectItemFactory,
    HealthcheckFactory,
    TaskCancelFactory,
    TaskListFactory,
    TaskRunFactory,
    WorkflowCancelFactory,
    WorkflowListFactory,
    WorkflowRunFactory,
)
from internal.ipc import (
    IPCPool,
    IPCRegistry,
    IPCServer,
    IPCWorkerFactory,
)
from internal.models import Actions, Actors


def parse_server_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--socket-path",
        type=Path,
        default=Path(".sddma.sock"),
    )
    parser.add_argument(
        "--max-pool-size",
        type=int,
        default=4,
    )

    return parser.parse_args()


async def run_server(
    socket_path: Path,
    max_pool_size: int,
) -> None:
    shutdown_event = asyncio.Event()
    loop = asyncio.get_running_loop()

    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, shutdown_event.set)

    registry = IPCRegistry()

    registry.register(
        Actors.SYSTEM,
        Actions.CHECK,
        HealthcheckFactory(),
    )

    registry.register(Actors.TASK, Actions.LIST, TaskListFactory())
    registry.register(Actors.TASK, Actions.RUN, TaskRunFactory())
    registry.register(Actors.TASK, Actions.CANCEL, TaskCancelFactory())

    registry.register(Actors.WORKFLOW, Actions.LIST, WorkflowListFactory())
    registry.register(Actors.WORKFLOW, Actions.RUN, WorkflowRunFactory())
    registry.register(Actors.WORKFLOW, Actions.CANCEL, WorkflowCancelFactory())

    registry.register(
        Actors.BUILDER,
        Actions.GET_STATE,
        BuilderGetStateFactory(),
    )
    registry.register(
        Actors.BUILDER,
        Actions.ADD_ITEM,
        BuilderAddItemFactory(),
    )
    registry.register(
        Actors.BUILDER,
        Actions.DELETE_ITEM,
        BuilderDeleteItemFactory(),
    )
    registry.register(
        Actors.BUILDER,
        Actions.MESSAGE,
        BuilderMessageFactory(),
    )
    registry.register(
        Actors.BUILDER,
        Actions.SELECT_ITEM,
        BuilderSelectItemFactory(),
    )
    registry.register(
        Actors.BUILDER,
        Actions.APPROVE_ITEM,
        BuilderApproveItemFactory(),
    )
    registry.register(
        Actors.BUILDER,
        Actions.APPROVE_SECTION,
        BuilderApproveSectionFactory(),
    )
    registry.register(
        Actors.BUILDER,
        Actions.SAVE,
        BuilderSaveFactory(),
    )

    worker_factory = IPCWorkerFactory(registry=registry)

    worker_pool = IPCPool(
        worker_factory=worker_factory,
        size=max_pool_size,
    )

    server_socket = socket.socket(
        socket.AF_UNIX,
        socket.SOCK_STREAM,
    )
    server_socket.bind(str(socket_path))
    server_socket.listen()
    server_socket.setblocking(False)

    server = IPCServer(
        server_socket=server_socket,
        worker_pool=worker_pool,
        shutdown_event=shutdown_event,
    )

    await server.run()
