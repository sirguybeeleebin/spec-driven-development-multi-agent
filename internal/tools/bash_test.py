import subprocess
from pathlib import Path
from unittest.mock import Mock

import pytest

from internal.tools.bash import (
    HEAD_LINES,
    MAX_LINES,
    TAIL_LINES,
    TIMEOUT_SEC,
    BashTool,
)


@pytest.fixture
def root(tmp_path: Path) -> Path:
    return tmp_path


@pytest.fixture
def tool(root: Path) -> BashTool:
    return BashTool(root=root)


def test_name_returns_bash_tool_name(tool: BashTool) -> None:
    assert tool.name == "bash"


def test_get_openai_schema_returns_function_schema(tool: BashTool) -> None:
    schema = tool.get_openai_schema()

    assert schema["type"] == "function"
    assert schema["function"]["name"] == tool.name
    assert schema["function"]["strict"] is True
    assert schema["function"]["parameters"] == {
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
    }


@pytest.mark.asyncio
async def test_execute_runs_command_in_workspace(
    tool: BashTool,
    root: Path,
) -> None:
    result = await tool.execute({"command": "pwd"})

    assert result["ok"] is True
    assert result["exit_code"] == 0
    assert result["output"] == str(root)
    assert result["error"] == ""
    assert result["line_count"] == 1
    assert result["truncated"] == 0


@pytest.mark.asyncio
async def test_execute_returns_stdout(
    tool: BashTool,
) -> None:
    result = await tool.execute({"command": "printf 'hello\\nworld\\n'"})

    assert result == {
        "ok": True,
        "exit_code": 0,
        "output": "hello\nworld",
        "error": "",
        "line_count": 2,
        "truncated": 0,
    }


@pytest.mark.asyncio
async def test_execute_returns_stderr(
    tool: BashTool,
) -> None:
    result = await tool.execute({"command": "echo error >&2"})

    assert result["ok"] is True
    assert result["error"] == "error\n"
    assert result["output"] == ""


@pytest.mark.asyncio
async def test_execute_returns_nonzero_exit_code(
    tool: BashTool,
) -> None:
    result = await tool.execute({"command": "exit 7"})

    assert result["ok"] is False
    assert result["exit_code"] == 7


@pytest.mark.asyncio
async def test_execute_supports_pipelines_and_command_chaining(
    tool: BashTool,
) -> None:
    result = await tool.execute({"command": "printf 'first\\nsecond\\n' | grep second && echo done"})

    assert result["ok"] is True
    assert result["output"] == "second\ndone"


@pytest.mark.asyncio
async def test_execute_preserves_unicode(
    tool: BashTool,
) -> None:
    result = await tool.execute({"command": "printf 'Привет, мир!\\nこんにちは\\n'"})

    assert result["output"] == "Привет, мир!\nこんにちは"
    assert result["line_count"] == 2


@pytest.mark.asyncio
async def test_execute_replaces_invalid_utf8_characters(
    tool: BashTool,
) -> None:
    result = await tool.execute({"command": "printf '\\377'"})

    assert result["output"] == "\ufffd"


@pytest.mark.asyncio
async def test_execute_does_not_truncate_output_at_maximum_line_count(
    tool: BashTool,
) -> None:
    command = f"seq 1 {MAX_LINES}"

    result = await tool.execute({"command": command})

    assert result["line_count"] == MAX_LINES
    assert result["truncated"] == 0
    assert result["output"].splitlines() == [str(number) for number in range(1, MAX_LINES + 1)]


@pytest.mark.asyncio
async def test_execute_truncates_output_to_head_and_tail(
    tool: BashTool,
) -> None:
    total = MAX_LINES + 10

    result = await tool.execute({"command": f"seq 1 {total}"})

    lines = result["output"].splitlines()

    assert result["line_count"] == total
    assert result["truncated"] == 10
    assert len(lines) == HEAD_LINES + 1 + TAIL_LINES
    assert lines[:HEAD_LINES] == [str(number) for number in range(1, HEAD_LINES + 1)]
    assert lines[HEAD_LINES] == "... [10 lines truncated] ..."
    assert lines[-TAIL_LINES:] == [str(number) for number in range(total - TAIL_LINES + 1, total + 1)]


@pytest.mark.asyncio
async def test_execute_truncates_large_stderr(
    tool: BashTool,
) -> None:
    result = await tool.execute({"command": "yes error | head -n 20000 >&2"})

    assert len(result["error"]) <= MAX_LINES * 200


@pytest.mark.asyncio
async def test_execute_returns_empty_output_for_empty_stdout(
    tool: BashTool,
) -> None:
    result = await tool.execute({"command": "true"})

    assert result["output"] == ""
    assert result["line_count"] == 0
    assert result["truncated"] == 0


@pytest.mark.asyncio
async def test_execute_raises_type_error_for_non_string_command(
    tool: BashTool,
) -> None:
    with pytest.raises(TypeError, match="'command' must be a string"):
        await tool.execute({"command": 123})


@pytest.mark.asyncio
async def test_execute_raises_key_error_when_command_is_missing(
    tool: BashTool,
) -> None:
    with pytest.raises(KeyError):
        await tool.execute({})


@pytest.mark.asyncio
async def test_execute_passes_expected_arguments_to_subprocess(
    tool: BashTool,
    root: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    completed = subprocess.CompletedProcess(
        args=[],
        returncode=0,
        stdout="output",
        stderr="",
    )
    run = Mock(return_value=completed)
    monkeypatch.setattr(subprocess, "run", run)

    result = await tool.execute({"command": "echo output"})

    run.assert_called_once_with(
        [
            "/bin/bash",
            "--noprofile",
            "--norc",
            "-c",
            "echo output",
        ],
        cwd=root.resolve(),
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        errors="replace",
        timeout=TIMEOUT_SEC,
        shell=False,
    )
    assert result["output"] == "output"


@pytest.mark.asyncio
async def test_execute_propagates_subprocess_timeout(
    tool: BashTool,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def raise_timeout(*args: object, **kwargs: object) -> None:
        raise subprocess.TimeoutExpired("sleep 60", TIMEOUT_SEC)

    monkeypatch.setattr(subprocess, "run", raise_timeout)

    with pytest.raises(subprocess.TimeoutExpired):
        await tool.execute({"command": "sleep 60"})


@pytest.mark.asyncio
async def test_execute_propagates_subprocess_error(
    tool: BashTool,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def raise_error(*args: object, **kwargs: object) -> None:
        raise OSError("subprocess failed")

    monkeypatch.setattr(subprocess, "run", raise_error)

    with pytest.raises(OSError, match="subprocess failed"):
        await tool.execute({"command": "echo output"})
