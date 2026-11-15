import subprocess
from pathlib import Path

import pytest

from models import Tools
from tools.bash import BashTool


def test_init_resolves_root(tmp_path: Path):
    tool = BashTool(root=tmp_path / "workspace" / "..")

    assert tool._root == tmp_path.resolve()


def test_init_uses_default_configuration(tmp_path: Path):
    tool = BashTool(root=tmp_path)

    assert tool._max_lines == 60
    assert tool._head_lines == 15
    assert tool._tail_lines == 45
    assert tool._timeout == 30.0


def test_init_accepts_custom_configuration(tmp_path: Path):
    tool = BashTool(
        root=tmp_path,
        max_lines=20,
        head_lines=5,
        tail_lines=15,
        timeout=10.0,
    )

    assert tool._max_lines == 20
    assert tool._head_lines == 5
    assert tool._tail_lines == 15
    assert tool._timeout == 10.0


def test_name_returns_bash_tool_name(tmp_path: Path):
    tool = BashTool(root=tmp_path)

    assert tool.name == Tools.BASH


def test_get_openai_schema(tmp_path: Path):
    tool = BashTool(root=tmp_path)

    assert tool.get_openai_schema() == {
        "type": "function",
        "function": {
            "name": Tools.BASH,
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


@pytest.mark.asyncio
async def test_execute_runs_command_in_workspace(tmp_path: Path):
    tool = BashTool(root=tmp_path)

    result = await tool.execute({"command": "echo hello"})

    assert result == {
        "ok": True,
        "exit_code": 0,
        "output": "hello",
        "error": "",
        "line_count": 1,
        "truncated": 0,
    }


@pytest.mark.asyncio
async def test_execute_returns_command_error(tmp_path: Path):
    tool = BashTool(root=tmp_path)

    result = await tool.execute({"command": "echo 'partial output'; echo 'command failed' >&2; exit 1"})

    assert result == {
        "ok": False,
        "exit_code": 1,
        "output": "partial output",
        "error": "command failed\n",
        "line_count": 1,
        "truncated": 0,
    }


@pytest.mark.asyncio
async def test_execute_handles_empty_output(tmp_path: Path):
    tool = BashTool(root=tmp_path)

    result = await tool.execute({"command": "true"})

    assert result == {
        "ok": True,
        "exit_code": 0,
        "output": "",
        "error": "",
        "line_count": 0,
        "truncated": 0,
    }


@pytest.mark.asyncio
async def test_execute_preserves_output_lines(tmp_path: Path):
    tool = BashTool(root=tmp_path)

    result = await tool.execute({"command": "printf 'first\\nsecond\\nthird\\n'"})

    assert result["output"] == "first\nsecond\nthird"
    assert result["line_count"] == 3
    assert result["truncated"] == 0


@pytest.mark.asyncio
async def test_execute_truncates_output_after_max_lines(tmp_path: Path):
    tool = BashTool(
        root=tmp_path,
        max_lines=4,
        head_lines=2,
        tail_lines=2,
    )

    result = await tool.execute({"command": "seq 1 7"})

    assert result == {
        "ok": True,
        "exit_code": 0,
        "output": ("1\n2\n... [3 lines truncated] ...\n6\n7"),
        "error": "",
        "line_count": 7,
        "truncated": 3,
    }


@pytest.mark.asyncio
async def test_execute_does_not_truncate_output_at_max_lines(tmp_path: Path):
    tool = BashTool(
        root=tmp_path,
        max_lines=3,
        head_lines=1,
        tail_lines=2,
    )

    output = "line 1\nline 2\nline 3"

    result = await tool.execute({"command": f"printf '%s' '{output}'"})

    assert result["output"] == output
    assert result["line_count"] == 3
    assert result["truncated"] == 0


@pytest.mark.asyncio
async def test_execute_limits_stderr_length(tmp_path: Path):
    tool = BashTool(root=tmp_path, max_lines=2)

    result = await tool.execute({"command": ("head -c 1000 /dev/zero | tr '\\0' x >&2; exit 1")})

    assert result["ok"] is False
    assert result["exit_code"] == 1
    assert result["error"] == "x" * 400
    assert len(result["error"]) == 400


@pytest.mark.asyncio
async def test_execute_replaces_invalid_output_encoding(tmp_path: Path):
    tool = BashTool(root=tmp_path)

    result = await tool.execute({"command": r"printf 'valid \377 output'"})

    assert result["output"] == "valid � output"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "command",
    [
        None,
        123,
        [],
        {},
    ],
)
async def test_execute_rejects_non_string_command(
    tmp_path: Path,
    command: object,
):
    tool = BashTool(root=tmp_path)

    with pytest.raises(TypeError, match="'command' must be a string"):
        await tool.execute({"command": command})


@pytest.mark.asyncio
async def test_execute_propagates_timeout(tmp_path: Path):
    tool = BashTool(root=tmp_path, timeout=0.1)

    with pytest.raises(subprocess.TimeoutExpired):
        await tool.execute({"command": "sleep 10"})


@pytest.mark.asyncio
async def test_execute_supports_command_pipelines(tmp_path: Path):
    tool = BashTool(root=tmp_path)
    command = "printf '1\\n2\\n' | tail -n 1"

    result = await tool.execute({"command": command})

    assert result["ok"] is True
    assert result["output"] == "2"
