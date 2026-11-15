from __future__ import annotations

import json

import pytest

from internal.guardrails import BashGuardrail
from internal.models import Tools


@pytest.fixture
def guardrail() -> BashGuardrail:
    return BashGuardrail()


def make_tool_call(
    command: str | None = None,
    *,
    name: str = Tools.BASH,
    arguments: dict | None = None,
) -> dict:
    if arguments is None:
        arguments = {} if command is None else {"command": command}

    return {
        "function": {
            "name": name,
            "arguments": json.dumps(arguments),
        }
    }


def test_allows_read_only_commands(guardrail: BashGuardrail) -> None:
    commands = [
        "ls -la",
        "pwd",
        "cat README.md",
        "head -n 10 README.md",
        "tail -n 10 README.md",
        "grep -R 'TODO' .",
        "find . -name '*.py'",
        "git status",
        "git diff",
        "git log --oneline -5",
        "python --version",
        "pytest -q",
        "ruff check .",
        "echo hello",
    ]

    for command in commands:
        assert guardrail.check(make_tool_call(command)) is None


def test_allows_pipeline(guardrail: BashGuardrail) -> None:
    command = "find . -name '*.py' | grep test | head -n 10"

    assert guardrail.check(make_tool_call(command)) is None


def test_allows_command_chaining(guardrail: BashGuardrail) -> None:
    commands = [
        "pwd && git status",
        "git status; git diff",
        "git status || echo failed",
    ]

    for command in commands:
        assert guardrail.check(make_tool_call(command)) is None


def test_ignores_non_bash_tool(guardrail: BashGuardrail) -> None:
    tool_call = make_tool_call(
        "mkdir test",
        name="read",
    )

    assert guardrail.check(tool_call) is None


def test_ignores_missing_function_name(guardrail: BashGuardrail) -> None:
    tool_call = {
        "function": {
            "arguments": "{}",
        }
    }

    assert guardrail.check(tool_call) is None


def test_rejects_missing_command(guardrail: BashGuardrail) -> None:
    with pytest.raises(
        ValueError,
        match="Bash tool must provide a command argument",
    ):
        guardrail.check(make_tool_call())


@pytest.mark.parametrize(
    "command",
    [
        None,
        123,
        [],
        {},
        True,
    ],
)
def test_rejects_non_string_command(
    guardrail: BashGuardrail,
    command: object,
) -> None:
    tool_call = make_tool_call(arguments={"command": command})

    with pytest.raises(
        ValueError,
        match="Bash tool must provide a command argument",
    ):
        guardrail.check(tool_call)


@pytest.mark.parametrize(
    "command",
    [
        "mkdir test",
        "touch test.txt",
        "cp source.txt target.txt",
        "mv source.txt target.txt",
        "install source.txt target.txt",
        "ln -s source target",
        "mktemp",
        "truncate -s 0 file.txt",
        "dd if=input of=output",
        "tee output.txt",
        "mknod device",
        "mkfifo pipe",
    ],
)
def test_rejects_write_commands(
    guardrail: BashGuardrail,
    command: str,
) -> None:
    with pytest.raises(
        ValueError,
        match="is not allowed",
    ):
        guardrail.check(make_tool_call(command))


@pytest.mark.parametrize(
    "command",
    [
        "echo hello > output.txt",
        "echo hello >> output.txt",
        "cat < input.txt",
        "command 2> error.log",
        "command 2>> error.log",
        "command &> output.log",
        "command <> file.txt",
    ],
)
def test_rejects_redirection(
    guardrail: BashGuardrail,
    command: str,
) -> None:
    with pytest.raises(
        ValueError,
        match="output redirection is not allowed",
    ):
        guardrail.check(make_tool_call(command))


@pytest.mark.parametrize(
    "command",
    [
        "git clone https://example.com/repo.git",
        "git worktree add ../worktree",
    ],
)
def test_rejects_git_write_operations(
    guardrail: BashGuardrail,
    command: str,
) -> None:
    with pytest.raises(
        ValueError,
        match="git .* is not allowed",
    ):
        guardrail.check(make_tool_call(command))


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        ("curl https://example.com -o output.txt", "curl"),
        ("curl https://example.com -O", "curl"),
        ("curl https://example.com --output output.txt", "curl"),
        ("curl https://example.com --output=output.txt", "curl"),
        ("wget https://example.com -o output.txt", "wget"),
        ("wget https://example.com -O output.txt", "wget"),
        ("wget https://example.com --output-document output.txt", "wget"),
        ("wget https://example.com --output-document=output.txt", "wget"),
    ],
)
def test_rejects_download_output_options(
    guardrail: BashGuardrail,
    command: str,
    expected: str,
) -> None:
    with pytest.raises(
        ValueError,
        match=f"{expected}.*output options are not allowed",
    ):
        guardrail.check(make_tool_call(command))


@pytest.mark.parametrize(
    "command",
    [
        "sed -i 's/old/new/' file.txt",
        "sed -i.bak 's/old/new/' file.txt",
        "sed --in-place 's/old/new/' file.txt",
        "sed --in-place=backup 's/old/new/' file.txt",
        "perl -i -pe 's/old/new/' file.txt",
        "perl -pi -e 's/old/new/' file.txt",
        "perl --in-place -pe 's/old/new/' file.txt",
        "perl --in-place=backup -pe 's/old/new/' file.txt",
    ],
)
def test_rejects_in_place_editing(
    guardrail: BashGuardrail,
    command: str,
) -> None:
    with pytest.raises(
        ValueError,
        match="is not allowed",
    ):
        guardrail.check(make_tool_call(command))


@pytest.mark.parametrize(
    "command",
    [
        "sed -n '1,10p' file.txt",
        "sed 's/old/new/' file.txt",
        "perl -ne 'print' file.txt",
        "curl https://example.com",
        "wget https://example.com",
    ],
)
def test_allows_read_only_variants(
    guardrail: BashGuardrail,
    command: str,
) -> None:
    assert guardrail.check(make_tool_call(command)) is None


def test_rejects_invalid_shell_syntax(guardrail: BashGuardrail) -> None:
    with pytest.raises(
        ValueError,
        match="Invalid bash command",
    ):
        guardrail.check(make_tool_call('echo "unterminated'))


def test_rejects_invalid_json_arguments(guardrail: BashGuardrail) -> None:
    tool_call = {
        "function": {
            "name": Tools.BASH,
            "arguments": "{invalid json",
        }
    }

    with pytest.raises(json.JSONDecodeError):
        guardrail.check(tool_call)
