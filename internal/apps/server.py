import argparse
import signal
import socket
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Event

from internal.factories import (
    TaskFactory,
    TaskSectionFactory,
    WorkflowFactory,
)
from internal.ipc import IPCRouter, IPCServer


def parse_server_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--socket-path",
        type=Path,
        default=Path.cwd() / ".sddma.sock",
    )
    parser.add_argument(
        "--max-workers",
        type=int,
        default=4,
    )

    return parser.parse_args()


def run_server(*, socket_path: Path, max_workers: int = 4) -> None:
    router = IPCRouter(
        task_factory=TaskFactory(),
        workflow_factory=WorkflowFactory(),
        task_section_factory=TaskSectionFactory(),
    )

    socket_path.parent.mkdir(parents=True, exist_ok=True)

    if socket_path.exists():
        socket_path.unlink()

    server_socket = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    stop_event = Event()

    def handle_signal(signum: int, frame: object) -> None:
        stop_event.set()

        try:
            server_socket.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass

    previous_handlers = {sig: signal.signal(sig, handle_signal) for sig in (signal.SIGINT, signal.SIGTERM)}

    try:
        server_socket.bind(str(socket_path))
        server_socket.listen()

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            server = IPCServer(
                socket=server_socket,
                router=router,
                executor=executor,
            )

            try:
                server.serve_forever()
            except OSError:
                if not stop_event.is_set():
                    raise

    finally:
        server_socket.close()

        for sig, handler in previous_handlers.items():
            signal.signal(sig, handler)

        if socket_path.exists():
            socket_path.unlink()
