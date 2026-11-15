from __future__ import annotations

import argparse
import asyncio
import os
import signal
import socket
import traceback
from pathlib import Path
from time import perf_counter

from internal.factories import (
    AddItemFactory,
    ApproveItemFactory,
    ApproveSectionFactory,
    BuildFactory,
    CancelTaskFactory,
    CancelWorkflowFactory,
    GetStateFactory,
    ListTasksFactory,
    ListWorkflowsFactory,
    MessageFactory,
    PreviewFactory,
    RunTaskFactory,
    RunWorkflowFactory,
    SaveFactory,
    SelectItemFactory,
)
from internal.ipc import IPCRouter, IPCServer
from internal.models import Actions, Actors


def parse_server_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--command-socket-path",
        type=Path,
        default=Path.cwd() / ".sddma.command.sock",
    )
    parser.add_argument(
        "--max-pool-size",
        type=int,
        default=4,
    )

    return parser.parse_args()


async def run_server(
    command_socket_path: Path,
    max_pool_size: int,
) -> None:
    started_at = perf_counter()

    print("\n[SERVER] Starting...", flush=True)
    print(f"[SERVER] PID: {os.getpid()}", flush=True)
    print(f"[SERVER] Socket path: {command_socket_path}", flush=True)
    print(f"[SERVER] Max pool size: {max_pool_size}", flush=True)

    if max_pool_size < 1:
        raise ValueError("max_pool_size must be greater than zero")

    print("[SERVER] Creating socket directory...", flush=True)
    command_socket_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    print("[SERVER] Removing stale socket...", flush=True)
    command_socket_path.unlink(missing_ok=True)

    command_socket = socket.socket(
        socket.AF_UNIX,
        socket.SOCK_STREAM,
    )

    shutdown_event = asyncio.Event()
    loop = asyncio.get_running_loop()

    try:
        print("[SERVER] Registering signal handlers...", flush=True)

        loop.add_signal_handler(signal.SIGINT, shutdown_event.set)
        loop.add_signal_handler(signal.SIGTERM, shutdown_event.set)

        print("[SERVER] SIGINT handler registered", flush=True)
        print("[SERVER] SIGTERM handler registered", flush=True)

        print("[SERVER] Binding socket...", flush=True)
        command_socket.bind(str(command_socket_path))

        print("[SERVER] Socket bound successfully", flush=True)

        print("[SERVER] Starting socket listener...", flush=True)
        command_socket.listen()
        command_socket.setblocking(False)

        print("[SERVER] Socket is listening", flush=True)
        print("[SERVER] Creating factories...", flush=True)

        list_tasks_factory = ListTasksFactory()
        run_task_factory = RunTaskFactory()
        cancel_task_factory = CancelTaskFactory()

        list_workflows_factory = ListWorkflowsFactory()
        run_workflow_factory = RunWorkflowFactory()
        cancel_workflow_factory = CancelWorkflowFactory()

        get_state_factory = GetStateFactory()
        add_item_factory = AddItemFactory()
        message_factory = MessageFactory()
        select_item_factory = SelectItemFactory()
        approve_item_factory = ApproveItemFactory()
        approve_section_factory = ApproveSectionFactory()
        build_factory = BuildFactory()
        preview_factory = PreviewFactory()
        save_factory = SaveFactory()

        print("[SERVER] Creating IPCRouter...", flush=True)

        router = IPCRouter()

        router.register(
            Actors.TASK,
            Actions.LIST,
            list_tasks_factory,
        )
        router.register(
            Actors.TASK,
            Actions.RUN,
            run_task_factory,
        )
        router.register(
            Actors.TASK,
            Actions.CANCEL,
            cancel_task_factory,
        )

        router.register(
            Actors.WORKFLOW,
            Actions.LIST,
            list_workflows_factory,
        )
        router.register(
            Actors.WORKFLOW,
            Actions.RUN,
            run_workflow_factory,
        )
        router.register(
            Actors.WORKFLOW,
            Actions.CANCEL,
            cancel_workflow_factory,
        )

        router.register(
            Actors.BUILDER,
            Actions.GET_STATE,
            get_state_factory,
        )
        router.register(
            Actors.BUILDER,
            Actions.ADD_ITEM,
            add_item_factory,
        )
        router.register(
            Actors.BUILDER,
            Actions.MESSAGE,
            message_factory,
        )
        router.register(
            Actors.BUILDER,
            Actions.SELECT_ITEM,
            select_item_factory,
        )
        router.register(
            Actors.BUILDER,
            Actions.APPROVE_ITEM,
            approve_item_factory,
        )
        router.register(
            Actors.BUILDER,
            Actions.APPROVE_SECTION,
            approve_section_factory,
        )
        router.register(
            Actors.BUILDER,
            Actions.BUILD,
            build_factory,
        )
        router.register(
            Actors.BUILDER,
            Actions.PREVIEW,
            preview_factory,
        )
        router.register(
            Actors.BUILDER,
            Actions.SAVE,
            save_factory,
        )

        print("[SERVER] IPCRouter created", flush=True)
        print("[SERVER] Creating IPCServer...", flush=True)

        ipc_server = IPCServer(
            router=router,
            semaphore=asyncio.Semaphore(max_pool_size),
            command_socket=command_socket,
            shutdown_event=shutdown_event,
        )

        print("[SERVER] IPCServer created", flush=True)
        print("[SERVER] Starting IPCServer.run()...", flush=True)

        await ipc_server.run()

        print("[SERVER] IPCServer.run() completed", flush=True)

    except asyncio.CancelledError:
        print("[SERVER] Server task cancelled", flush=True)
        raise

    except Exception as error:
        print(
            f"[SERVER] Fatal error: {type(error).__name__}: {error}",
            flush=True,
        )
        traceback.print_exc()
        raise

    finally:
        print("\n[SERVER] Cleaning up...", flush=True)

        print("[SERVER] Removing signal handlers...", flush=True)
        loop.remove_signal_handler(signal.SIGINT)
        loop.remove_signal_handler(signal.SIGTERM)

        print("[SERVER] Closing command socket...", flush=True)
        command_socket.close()

        print("[SERVER] Removing socket file...", flush=True)
        command_socket_path.unlink(missing_ok=True)

        print(
            f"[SERVER] Shutdown completed in {perf_counter() - started_at:.3f}s",
            flush=True,
        )
