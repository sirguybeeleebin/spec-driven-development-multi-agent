import json
import socket
from concurrent.futures import ThreadPoolExecutor
from typing import Protocol


class IPCRouter(Protocol):
    def route(self, request: dict) -> dict: ...


class IPCServer:
    def __init__(
        self,
        *,
        socket: socket.socket,
        router: IPCRouter,
        executor: ThreadPoolExecutor,
    ) -> None:
        self._socket = socket
        self._router = router
        self._executor = executor

    def serve_forever(self) -> None:
        def handle_connection(connection: socket.socket) -> None:
            with connection:
                buffer = b""

                while b"\n" not in buffer:
                    chunk = connection.recv(4096)

                    if not chunk:
                        return

                    buffer += chunk

                line, _, _ = buffer.partition(b"\n")

                try:
                    request = json.loads(line)
                    result = self._router.route(request)
                except Exception as error:
                    result = {
                        "error": str(error),
                        "type": type(error).__name__,
                    }

                response = (json.dumps(result) + "\n").encode()
                connection.sendall(response)

        while True:
            connection, _ = self._socket.accept()
            self._executor.submit(handle_connection, connection)
