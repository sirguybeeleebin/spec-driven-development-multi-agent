import subprocess
from pathlib import Path

from internal.models import Tools


class BashTool:
    def __init__(
        self,
        *,
        root: Path,
        max_lines: int = 60,
        head_lines: int = 15,
        tail_lines: int = 45,
        timeout: float = 30.0,
    ) -> None:
        self._root = root.resolve()
        self._max_lines = max_lines
        self._head_lines = head_lines
        self._tail_lines = tail_lines
        self._timeout = timeout

    @property
    def name(self) -> str:
        return Tools.BASH

    def get_openai_schema(self) -> dict:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": (
                    "Execute terminal commands in the project workspace. "
                    "Use this tool to inspect project files, explore the codebase, "
                    "check command output, run tests, and verify implementation results. "
                    "Supports command pipelines and chaining."
                ),
                "strict": True,
                "parameters": {
                    "type": "object",
                    "properties": {
                        "command": {
                            "type": "string",
                            "description": (
                                "Shell command to execute from the project root directory. "
                                "Use workspace-relative paths. "
                                "The command can inspect files, search code, "
                                "check project configuration, or run tests."
                            ),
                        },
                    },
                    "required": ["command"],
                    "additionalProperties": False,
                },
            },
        }

    async def execute(self, args: dict[str, object]) -> dict[str, object]:
        command = args["command"]

        if not isinstance(command, str):
            raise TypeError("'command' must be a string")

        result = subprocess.run(
            [
                "/bin/bash",
                "--noprofile",
                "--norc",
                "-c",
                command,
            ],
            cwd=self._root,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=self._timeout,
            shell=False,
        )

        output = result.stdout or ""
        error = result.stderr or ""
        lines = output.splitlines()
        total = len(lines)

        if total <= self._max_lines:
            formatted_output = "\n".join(lines)
            truncated = 0
        else:
            truncated = total - self._max_lines
            formatted_output = "\n".join(
                [
                    *lines[: self._head_lines],
                    f"... [{truncated} lines truncated] ...",
                    *lines[-self._tail_lines :],
                ]
            )

        return {
            "ok": result.returncode == 0,
            "exit_code": result.returncode,
            "output": formatted_output,
            "error": error[: self._max_lines * 200],
            "line_count": total,
            "truncated": truncated,
        }
