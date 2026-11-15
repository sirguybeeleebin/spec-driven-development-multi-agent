from __future__ import annotations

from pathlib import Path

import pytest

from internal.models import Tools
from internal.tools.bash import BashTool


def create_tool(
    root: Path,
    *,
    max_lines: int = 60,
    head_lines: int = 15,
    tail_lines: int = 45,
    timeout: float = 30.0,
) -> BashTool:
    return BashTool(
        root=root,
        max_lines=max_lines,
        head_lines=head_lines,
        tail_lines=tail_lines,
        timeout=timeout,
    )


def test_name() -> None:
    tool = create_tool(Path.cwd())

    assert tool.name == Tools.BASH


def test_get_openai_schema() -> None:
    tool = create_tool(Path.cwd())

    schema = tool.get_openai_schema()

    assert schema["type"] == "function"
    assert schema["function"]["name"] == Tools.BASH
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
async def test_execute_command(tmp_path: Path) -> None:
    tool = create_tool(tmp_path)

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
async def test_execute_command_in_workspace(tmp_path: Path) -> None:
    tool = create_tool(tmp_path)

    result = await tool.execute({"command": "pwd"})

    assert result["ok"] is True
    assert result["output"] == str(tmp_path.resolve())


@pytest.mark.asyncio
async def test_execute_command_can_read_workspace_files(
    tmp_path: Path,
) -> None:
    (tmp_path / "example.txt").write_text("workspace content", encoding="utf-8")
    tool = create_tool(tmp_path)

    result = await tool.execute({"command": "cat example.txt"})

    assert result["ok"] is True
    assert result["output"] == "workspace content"


@pytest.mark.asyncio
async def test_execute_command_supports_pipelines(
    tmp_path: Path,
) -> None:
    tool = create_tool(tmp_path)

    result = await tool.execute({"command": "printf 'first\\nsecond\\n' | grep second"})

    assert result["ok"] is True
    assert result["output"] == "second"


@pytest.mark.asyncio
async def test_execute_command_supports_chaining(
    tmp_path: Path,
) -> None:
    tool = create_tool(tmp_path)

    result = await tool.execute({"command": "printf first && printf second"})

    assert result["ok"] is True
    assert result["output"] == "firstsecond"


@pytest.mark.asyncio
async def test_execute_command_returns_nonzero_exit_code(
    tmp_path: Path,
) -> None:
    tool = create_tool(tmp_path)

    result = await tool.execute({"command": "exit 7"})

    assert result["ok"] is False
    assert result["exit_code"] == 7


@pytest.mark.asyncio
async def test_execute_command_returns_stderr(
    tmp_path: Path,
) -> None:
    tool = create_tool(tmp_path)

    result = await tool.execute({"command": "printf 'error message' >&2"})

    assert result["ok"] is True
    assert result["error"] == "error message"


@pytest.mark.asyncio
async def test_execute_command_returns_stdout_and_stderr(
    tmp_path: Path,
) -> None:
    tool = create_tool(tmp_path)

    result = await tool.execute({"command": "printf 'output'; printf 'error' >&2"})

    assert result["output"] == "output"
    assert result["error"] == "error"


@pytest.mark.asyncio
async def test_execute_command_replaces_invalid_utf8(
    tmp_path: Path,
) -> None:
    tool = create_tool(tmp_path)

    result = await tool.execute({"command": "printf '\\377'"})

    assert result["ok"] is True
    assert result["output"] == "\ufffd"


@pytest.mark.asyncio
async def test_execute_empty_output(tmp_path: Path) -> None:
    tool = create_tool(tmp_path)

    result = await tool.execute({"command": "true"})

    assert result["ok"] is True
    assert result["output"] == ""
    assert result["error"] == ""
    assert result["line_count"] == 0
    assert result["truncated"] == 0


@pytest.mark.asyncio
async def test_execute_output_within_max_lines(
    tmp_path: Path,
) -> None:
    tool = create_tool(
        tmp_path,
        max_lines=3,
        head_lines=1,
        tail_lines=2,
    )

    result = await tool.execute({"command": "printf 'one\\ntwo\\nthree\\n'"})

    assert result["output"] == "one\ntwo\nthree"
    assert result["line_count"] == 3
    assert result["truncated"] == 0


@pytest.mark.asyncio
async def test_execute_truncates_output(
    tmp_path: Path,
) -> None:
    tool = create_tool(
        tmp_path,
        max_lines=4,
        head_lines=2,
        tail_lines=2,
    )

    result = await tool.execute({"command": "seq 1 8"})

    assert result["ok"] is True
    assert result["output"] == ("1\n2\n... [4 lines truncated] ...\n7\n8")
    assert result["line_count"] == 8
    assert result["truncated"] == 4


@pytest.mark.asyncio
async def test_execute_truncates_only_middle_lines(
    tmp_path: Path,
) -> None:
    tool = create_tool(
        tmp_path,
        max_lines=4,
        head_lines=2,
        tail_lines=2,
    )

    result = await tool.execute({"command": "seq 1 10"})

    assert result["output"].splitlines() == [
        "1",
        "2",
        "... [6 lines truncated] ...",
        "9",
        "10",
    ]
    assert result["truncated"] == 6


@pytest.mark.asyncio
async def test_execute_counts_all_output_lines(
    tmp_path: Path,
) -> None:
    tool = create_tool(
        tmp_path,
        max_lines=2,
        head_lines=1,
        tail_lines=1,
    )

    result = await tool.execute({"command": "seq 1 100"})

    assert result["line_count"] == 100
    assert result["truncated"] == 98


@pytest.mark.asyncio
async def test_execute_accepts_empty_command(
    tmp_path: Path,
) -> None:
    tool = create_tool(tmp_path)

    result = await tool.execute({"command": ""})

    assert result["ok"] is True
    assert result["exit_code"] == 0
    assert result["output"] == ""


@pytest.mark.asyncio
async def test_execute_rejects_non_string_command(
    tmp_path: Path,
) -> None:
    tool = create_tool(tmp_path)

    with pytest.raises(TypeError, match="'command' must be a string"):
        await tool.execute({"command": 123})


@pytest.mark.asyncio
async def test_execute_propagates_missing_command_error(
    tmp_path: Path,
) -> None:
    tool = create_tool(tmp_path)

    with pytest.raises(KeyError, match="command"):
        await tool.execute({})
