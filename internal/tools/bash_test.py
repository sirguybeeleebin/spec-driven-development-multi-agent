from subprocess import CompletedProcess, TimeoutExpired
from unittest.mock import patch

import pytest

from internal.models import Tools
from internal.tools.bash import (
    HEAD_LINES,
    MAX_LINES,
    TAIL_LINES,
    TIMEOUT_SEC,
    BashTool,
)


@pytest.fixture
def root(tmp_path):
    return tmp_path


@pytest.fixture
def tool(root):
    return BashTool(root=root)


def test_name_returns_bash_tool_name(tool):
    assert tool.name == Tools.BASH


def test_get_openai_schema_returns_expected_schema(tool):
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


@patch("internal.tools.bash.subprocess.run")
def test_execute_runs_command(mock_run, tool, root):
    mock_run.return_value = CompletedProcess(
        args=[],
        returncode=0,
        stdout="hello\n",
        stderr="",
    )

    result = tool.execute({"command": "echo hello"})

    mock_run.assert_called_once_with(
        [
            "/bin/bash",
            "--noprofile",
            "--norc",
            "-c",
            "echo hello",
        ],
        cwd=root.resolve(),
        stdin=__import__("subprocess").DEVNULL,
        capture_output=True,
        text=True,
        errors="replace",
        timeout=TIMEOUT_SEC,
        shell=False,
    )
    assert result == {
        "ok": True,
        "exit_code": 0,
        "output": "hello",
        "error": "",
        "line_count": 1,
        "truncated": 0,
    }


@patch("internal.tools.bash.subprocess.run")
def test_execute_uses_resolved_workspace_root(mock_run, tmp_path):
    root = tmp_path / "workspace"
    root.mkdir()
    tool = BashTool(root=root / ".." / "workspace")
    mock_run.return_value = CompletedProcess(
        args=[],
        returncode=0,
        stdout="",
        stderr="",
    )

    tool.execute({"command": "pwd"})

    assert mock_run.call_args.kwargs["cwd"] == root.resolve()


@patch("internal.tools.bash.subprocess.run")
def test_execute_returns_success_for_zero_exit_code(mock_run, tool):
    mock_run.return_value = CompletedProcess(
        args=[],
        returncode=0,
        stdout="success",
        stderr="",
    )

    result = tool.execute({"command": "true"})

    assert result["ok"] is True
    assert result["exit_code"] == 0


@patch("internal.tools.bash.subprocess.run")
def test_execute_returns_failure_for_nonzero_exit_code(mock_run, tool):
    mock_run.return_value = CompletedProcess(
        args=[],
        returncode=1,
        stdout="",
        stderr="command failed",
    )

    result = tool.execute({"command": "false"})

    assert result["ok"] is False
    assert result["exit_code"] == 1
    assert result["error"] == "command failed"


@patch("internal.tools.bash.subprocess.run")
def test_execute_returns_stdout(mock_run, tool):
    mock_run.return_value = CompletedProcess(
        args=[],
        returncode=0,
        stdout="first\nsecond\nthird\n",
        stderr="",
    )

    result = tool.execute({"command": "printf output"})

    assert result["output"] == "first\nsecond\nthird"
    assert result["line_count"] == 3


@patch("internal.tools.bash.subprocess.run")
def test_execute_returns_stderr(mock_run, tool):
    mock_run.return_value = CompletedProcess(
        args=[],
        returncode=1,
        stdout="",
        stderr="error message\n",
    )

    result = tool.execute({"command": "echo error >&2"})

    assert result["error"] == "error message\n"


@patch("internal.tools.bash.subprocess.run")
def test_execute_handles_empty_stdout_and_stderr(mock_run, tool):
    mock_run.return_value = CompletedProcess(
        args=[],
        returncode=0,
        stdout=None,
        stderr=None,
    )

    result = tool.execute({"command": "true"})

    assert result["output"] == ""
    assert result["error"] == ""
    assert result["line_count"] == 0
    assert result["truncated"] == 0


@patch("internal.tools.bash.subprocess.run")
def test_execute_does_not_truncate_output_with_maximum_line_count(
    mock_run,
    tool,
):
    lines = [f"line {i}" for i in range(MAX_LINES)]
    mock_run.return_value = CompletedProcess(
        args=[],
        returncode=0,
        stdout="\n".join(lines),
        stderr="",
    )

    result = tool.execute({"command": "generate output"})

    assert result["output"] == "\n".join(lines)
    assert result["line_count"] == MAX_LINES
    assert result["truncated"] == 0


@patch("internal.tools.bash.subprocess.run")
def test_execute_truncates_output_with_more_than_maximum_lines(
    mock_run,
    tool,
):
    lines = [f"line {i}" for i in range(MAX_LINES + 10)]
    mock_run.return_value = CompletedProcess(
        args=[],
        returncode=0,
        stdout="\n".join(lines),
        stderr="",
    )

    result = tool.execute({"command": "generate output"})

    expected_output = "\n".join(
        [
            *lines[:HEAD_LINES],
            "... [10 lines truncated] ...",
            *lines[-TAIL_LINES:],
        ]
    )

    assert result["output"] == expected_output
    assert result["line_count"] == MAX_LINES + 10
    assert result["truncated"] == 10


@patch("internal.tools.bash.subprocess.run")
def test_execute_preserves_first_lines_when_truncating(mock_run, tool):
    lines = [f"line {i}" for i in range(MAX_LINES + 5)]
    mock_run.return_value = CompletedProcess(
        args=[],
        returncode=0,
        stdout="\n".join(lines),
        stderr="",
    )

    result = tool.execute({"command": "generate output"})

    output_lines = result["output"].splitlines()

    assert output_lines[:HEAD_LINES] == lines[:HEAD_LINES]


@patch("internal.tools.bash.subprocess.run")
def test_execute_preserves_last_lines_when_truncating(mock_run, tool):
    lines = [f"line {i}" for i in range(MAX_LINES + 5)]
    mock_run.return_value = CompletedProcess(
        args=[],
        returncode=0,
        stdout="\n".join(lines),
        stderr="",
    )

    result = tool.execute({"command": "generate output"})

    output_lines = result["output"].splitlines()

    assert output_lines[-TAIL_LINES:] == lines[-TAIL_LINES:]


@patch("internal.tools.bash.subprocess.run")
def test_execute_truncates_stderr_to_maximum_length(mock_run, tool):
    error = "x" * (MAX_LINES * 200 + 100)
    mock_run.return_value = CompletedProcess(
        args=[],
        returncode=1,
        stdout="",
        stderr=error,
    )

    result = tool.execute({"command": "generate error"})

    assert result["error"] == error[: MAX_LINES * 200]
    assert len(result["error"]) == MAX_LINES * 200


@patch("internal.tools.bash.subprocess.run")
def test_execute_does_not_truncate_stderr_within_limit(mock_run, tool):
    error = "x" * (MAX_LINES * 200)
    mock_run.return_value = CompletedProcess(
        args=[],
        returncode=1,
        stdout="",
        stderr=error,
    )

    result = tool.execute({"command": "generate error"})

    assert result["error"] == error


@pytest.mark.parametrize("command", [None, 123, [], {}])
def test_execute_rejects_non_string_command(tool, command):
    with pytest.raises(TypeError, match="'command' must be a string"):
        tool.execute({"command": command})


@patch("internal.tools.bash.subprocess.run")
def test_execute_propagates_timeout(mock_run, tool):
    mock_run.side_effect = TimeoutExpired("sleep 60", TIMEOUT_SEC)

    with pytest.raises(TimeoutExpired):
        tool.execute({"command": "sleep 60"})

    mock_run.assert_called_once()


@patch("internal.tools.bash.subprocess.run")
def test_execute_propagates_subprocess_errors(mock_run, tool):
    mock_run.side_effect = OSError("Unable to execute bash")

    with pytest.raises(OSError, match="Unable to execute bash"):
        tool.execute({"command": "echo hello"})


@patch("internal.tools.bash.subprocess.run")
def test_execute_preserves_multiline_output_without_trailing_newline(
    mock_run,
    tool,
):
    mock_run.return_value = CompletedProcess(
        args=[],
        returncode=0,
        stdout="first\nsecond",
        stderr="",
    )

    result = tool.execute({"command": "printf output"})

    assert result["output"] == "first\nsecond"
    assert result["line_count"] == 2


@patch("internal.tools.bash.subprocess.run")
def test_execute_counts_empty_lines(mock_run, tool):
    mock_run.return_value = CompletedProcess(
        args=[],
        returncode=0,
        stdout="first\n\nthird\n",
        stderr="",
    )

    result = tool.execute({"command": "printf output"})

    assert result["output"] == "first\n\nthird"
    assert result["line_count"] == 3


@patch("internal.tools.bash.subprocess.run")
def test_execute_supports_shell_pipelines_and_chaining(mock_run, tool):
    mock_run.return_value = CompletedProcess(
        args=[],
        returncode=0,
        stdout="result",
        stderr="",
    )

    result = tool.execute({"command": "printf hello | cat && printf result"})

    assert result["ok"] is True
    assert result["output"] == "result"
    assert mock_run.call_args.args[0][-1] == ("printf hello | cat && printf result")


@patch("internal.tools.bash.subprocess.run")
def test_execute_replaces_invalid_output_encoding(mock_run, tool):
    mock_run.return_value = CompletedProcess(
        args=[],
        returncode=0,
        stdout="hello\ufffd",
        stderr="",
    )

    result = tool.execute({"command": "printf output"})

    assert result["output"] == "hello\ufffd"
    assert mock_run.call_args.kwargs["errors"] == "replace"
