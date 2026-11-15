import asyncio
import subprocess

import pytest

from internal.models import Tools
from internal.tools.bash import BashTool

MAX_LINES = 60
HEAD_LINES = 15
TAIL_LINES = 45
TIMEOUT = 0.1


def test_name_returns_bash_tool_name(tmp_path):
    tool = BashTool(root=tmp_path)

    assert tool.name == Tools.BASH


def test_get_openai_schema_returns_valid_schema(tmp_path):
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


def test_execute_runs_command_in_workspace(tmp_path):
    tool = BashTool(root=tmp_path)
    (tmp_path / "example.txt").write_text("workspace content", encoding="utf-8")

    result = asyncio.run(tool.execute({"command": "cat example.txt"}))

    assert result == {
        "ok": True,
        "exit_code": 0,
        "output": "workspace content",
        "error": "",
        "line_count": 1,
        "truncated": 0,
    }


def test_execute_returns_stdout(tmp_path):
    tool = BashTool(root=tmp_path)

    result = asyncio.run(tool.execute({"command": "printf 'first\\nsecond\\n'"}))

    assert result["output"] == "first\nsecond"
    assert result["line_count"] == 2
    assert result["ok"] is True


def test_execute_returns_stderr(tmp_path):
    tool = BashTool(root=tmp_path)

    result = asyncio.run(tool.execute({"command": "printf 'error message' >&2"}))

    assert result["error"] == "error message"
    assert result["output"] == ""
    assert result["ok"] is True


def test_execute_returns_nonzero_exit_code(tmp_path):
    tool = BashTool(root=tmp_path)

    result = asyncio.run(tool.execute({"command": "exit 7"}))

    assert result == {
        "ok": False,
        "exit_code": 7,
        "output": "",
        "error": "",
        "line_count": 0,
        "truncated": 0,
    }


def test_execute_supports_pipelines(tmp_path):
    tool = BashTool(root=tmp_path)

    result = asyncio.run(tool.execute({"command": "printf 'alpha\\nbeta\\n' | grep beta"}))

    assert result["ok"] is True
    assert result["output"] == "beta"
    assert result["line_count"] == 1


def test_execute_supports_chained_commands(tmp_path):
    tool = BashTool(root=tmp_path)

    result = asyncio.run(tool.execute({"command": "printf 'first\\n'; printf 'second\\n'"}))

    assert result["ok"] is True
    assert result["output"] == "first\nsecond"
    assert result["line_count"] == 2


def test_execute_uses_workspace_as_current_directory(tmp_path):
    tool = BashTool(root=tmp_path)

    result = asyncio.run(tool.execute({"command": "pwd"}))

    assert result["output"] == str(tmp_path.resolve())


def test_execute_handles_empty_output(tmp_path):
    tool = BashTool(root=tmp_path)

    result = asyncio.run(tool.execute({"command": "true"}))

    assert result == {
        "ok": True,
        "exit_code": 0,
        "output": "",
        "error": "",
        "line_count": 0,
        "truncated": 0,
    }


def test_execute_preserves_unicode_output(tmp_path):
    tool = BashTool(root=tmp_path)

    result = asyncio.run(
        tool.execute({"command": ("printf '\\320\\237\\321\\200\\320\\270\\320\\262\\320\\265\\321\\202'")})
    )

    assert result["output"] == "Привет"
    assert result["line_count"] == 1


def test_execute_replaces_invalid_utf8_output(tmp_path):
    tool = BashTool(root=tmp_path)

    result = asyncio.run(tool.execute({"command": "printf '\\377'"}))

    assert result["ok"] is True
    assert result["output"] == "\ufffd"


def test_execute_does_not_truncate_output_at_max_lines(tmp_path):
    tool = BashTool(
        root=tmp_path,
        max_lines=MAX_LINES,
        head_lines=HEAD_LINES,
        tail_lines=TAIL_LINES,
    )

    result = asyncio.run(tool.execute({"command": f"seq 1 {MAX_LINES}"}))

    assert result["ok"] is True
    assert result["line_count"] == MAX_LINES
    assert result["truncated"] == 0
    assert result["output"].splitlines() == [str(number) for number in range(1, MAX_LINES + 1)]


def test_execute_truncates_output_over_max_lines(tmp_path):
    tool = BashTool(
        root=tmp_path,
        max_lines=MAX_LINES,
        head_lines=HEAD_LINES,
        tail_lines=TAIL_LINES,
    )
    total_lines = MAX_LINES + 10

    result = asyncio.run(tool.execute({"command": f"seq 1 {total_lines}"}))

    expected_lines = [
        *[str(number) for number in range(1, HEAD_LINES + 1)],
        f"... [{total_lines - MAX_LINES} lines truncated] ...",
        *[str(number) for number in range(total_lines - TAIL_LINES + 1, total_lines + 1)],
    ]

    assert result["ok"] is True
    assert result["line_count"] == total_lines
    assert result["truncated"] == total_lines - MAX_LINES
    assert result["output"].splitlines() == expected_lines
    assert len(result["output"].splitlines()) == MAX_LINES + 1


def test_execute_preserves_first_and_last_lines_when_truncated(tmp_path):
    tool = BashTool(
        root=tmp_path,
        max_lines=MAX_LINES,
        head_lines=HEAD_LINES,
        tail_lines=TAIL_LINES,
    )
    total_lines = 100

    result = asyncio.run(tool.execute({"command": f"seq 1 {total_lines}"}))

    output_lines = result["output"].splitlines()

    assert output_lines[:HEAD_LINES] == [str(number) for number in range(1, HEAD_LINES + 1)]
    assert output_lines[HEAD_LINES] == "... [40 lines truncated] ..."
    assert output_lines[-TAIL_LINES:] == [
        str(number) for number in range(total_lines - TAIL_LINES + 1, total_lines + 1)
    ]


def test_execute_limits_stderr_length(tmp_path):
    tool = BashTool(
        root=tmp_path,
        max_lines=MAX_LINES,
    )
    max_error_length = MAX_LINES * 200

    result = asyncio.run(tool.execute({"command": ("python -c 'import sys; sys.stderr.write(\"x\" * 13000)'")}))

    assert len(result["error"]) == max_error_length
    assert result["ok"] is True


def test_execute_returns_stdout_and_stderr_together(tmp_path):
    tool = BashTool(root=tmp_path)

    result = asyncio.run(tool.execute({"command": ("printf 'standard output\\n'; printf 'standard error\\n' >&2")}))

    assert result["ok"] is True
    assert result["output"] == "standard output"
    assert result["error"] == "standard error\n"


@pytest.mark.parametrize(
    "command",
    [
        123,
        None,
        [],
        {},
    ],
)
def test_execute_rejects_non_string_command(tmp_path, command):
    tool = BashTool(root=tmp_path)

    with pytest.raises(TypeError, match="'command' must be a string"):
        asyncio.run(tool.execute({"command": command}))


def test_execute_rejects_missing_command_argument(tmp_path):
    tool = BashTool(root=tmp_path)

    with pytest.raises(KeyError, match="command"):
        asyncio.run(tool.execute({}))


def test_execute_raises_timeout_error(tmp_path):
    tool = BashTool(
        root=tmp_path,
        timeout=TIMEOUT,
    )

    with pytest.raises(subprocess.TimeoutExpired):
        asyncio.run(tool.execute({"command": "sleep 1"}))


def test_execute_uses_configured_timeout(tmp_path):
    tool = BashTool(
        root=tmp_path,
        timeout=TIMEOUT,
    )

    with pytest.raises(subprocess.TimeoutExpired):
        asyncio.run(tool.execute({"command": "sleep 1"}))


def test_execute_uses_custom_output_limits(tmp_path):
    tool = BashTool(
        root=tmp_path,
        max_lines=5,
        head_lines=2,
        tail_lines=3,
    )

    result = asyncio.run(tool.execute({"command": "seq 1 10"}))

    assert result["line_count"] == 10
    assert result["truncated"] == 5
    assert result["output"].splitlines() == [
        "1",
        "2",
        "... [5 lines truncated] ...",
        "8",
        "9",
        "10",
    ]
