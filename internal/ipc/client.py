import json
import socket
from pathlib import Path


class IPCClient:
    def __init__(self, *, socket_path: Path) -> None:
        self._socket_path = socket_path
        self._socket: socket.socket | None = None

    def __enter__(self) -> "IPCClient":
        self._socket = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self._socket.connect(str(self._socket_path))
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        if self._socket is not None:
            self._socket.close()
            self._socket = None

    def send(self, request: dict) -> dict:
        self._socket.sendall((json.dumps(request) + "\n").encode())

        response = b""

        while not response.endswith(b"\n"):
            chunk = self._socket.recv(65536)

            if not chunk:
                break

            response += chunk

        return json.loads(response)
