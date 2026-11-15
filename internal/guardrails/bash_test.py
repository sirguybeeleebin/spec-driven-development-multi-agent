from __future__ import annotations

import json

import pytest

from internal.guardrails.bash import BashGuardrail
from internal.models import Tools


@pytest.fixture
def guardrail() -> BashGuardrail:
    return BashGuardrail()


def make_tool_call(
    command: str,
    name: str = Tools.BASH,
) -> dict:
    return {
        "function": {
            "name": name,
            "arguments": json.dumps({"command": command}),
        },
    }


@pytest.mark.parametrize(
    "command",
    [
        "ls",
        "ls -la",
        "pwd",
        "cat file.txt",
        "head -n 10 file.txt",
        "tail -n 10 file.txt",
        "grep pattern file.txt",
        "find . -name '*.py'",
        "git status",
        "git log",
        "git diff",
        "git branch",
        "git show HEAD",
        "python --version",
        "python -c 'print(1)'",
        "pytest",
        "ruff check .",
        "sed -n '1,10p' file.txt",
        "perl -ne 'print' file.txt",
        "curl https://example.com",
        "wget https://example.com",
        "echo 'hello world'",
    ],
)
def test_check_allows_readonly_commands(
    guardrail: BashGuardrail,
    command: str,
) -> None:
    guardrail.check(make_tool_call(command))


@pytest.mark.parametrize(
    "command",
    [
        "mkdir folder",
        "touch file.txt",
        "cp source.txt destination.txt",
        "mv source.txt destination.txt",
        "install source.txt destination.txt",
        "ln -s source.txt link.txt",
        "mktemp",
        "truncate -s 0 file.txt",
        "dd if=input of=output",
        "tee output.txt",
        "mknod device",
        "mkfifo pipe",
    ],
)
def test_check_rejects_write_commands(
    guardrail: BashGuardrail,
    command: str,
) -> None:
    with pytest.raises(ValueError, match="is not allowed"):
        guardrail.check(make_tool_call(command))


@pytest.mark.parametrize(
    "command",
    [
        "echo hello > file.txt",
        "cat < file.txt",
        "command 2> error.log",
        "command >> output.log",
        "command 2>&1",
        "command <<< input",
    ],
)
def test_check_rejects_redirection(
    guardrail: BashGuardrail,
    command: str,
) -> None:
    with pytest.raises(ValueError, match="output redirection is not allowed"):
        guardrail.check(make_tool_call(command))


@pytest.mark.parametrize(
    "command",
    [
        "git clone https://example.com/repository.git",
        "git worktree add ../worktree",
        "/usr/bin/git clone https://example.com/repository.git",
        "/usr/bin/git worktree add ../worktree",
    ],
)
def test_check_rejects_git_clone_and_worktree(
    guardrail: BashGuardrail,
    command: str,
) -> None:
    with pytest.raises(ValueError, match="git"):
        guardrail.check(make_tool_call(command))


@pytest.mark.parametrize(
    ("command", "message"),
    [
        ("curl -o output.txt https://example.com", "curl"),
        ("curl -O https://example.com/file.txt", "curl"),
        ("curl --output output.txt https://example.com", "curl"),
        ("curl --output=output.txt https://example.com", "curl"),
        ("wget -o output.txt https://example.com", "wget"),
        ("wget -O output.txt https://example.com", "wget"),
        ("wget --output-document output.txt https://example.com", "wget"),
        ("wget --output-document=output.txt https://example.com", "wget"),
    ],
)
def test_check_rejects_download_output_options(
    guardrail: BashGuardrail,
    command: str,
    message: str,
) -> None:
    with pytest.raises(ValueError, match=message):
        guardrail.check(make_tool_call(command))


@pytest.mark.parametrize(
    ("command", "message"),
    [
        ("sed -i 's/old/new/' file.txt", "sed"),
        ("sed -ibak 's/old/new/' file.txt", "sed"),
        ("sed --in-place 's/old/new/' file.txt", "sed"),
        ("sed --in-place=backup 's/old/new/' file.txt", "sed"),
        ("perl -i -pe 's/old/new/' file.txt", "perl"),
        ("perl -ibak -pe 's/old/new/' file.txt", "perl"),
        ("perl --in-place -pe 's/old/new/' file.txt", "perl"),
        ("perl --in-place=backup -pe 's/old/new/' file.txt", "perl"),
    ],
)
def test_check_rejects_in_place_edits(
    guardrail: BashGuardrail,
    command: str,
    message: str,
) -> None:
    with pytest.raises(ValueError, match=message):
        guardrail.check(make_tool_call(command))


@pytest.mark.parametrize(
    "command",
    [
        "sed -n '1,10p' file.txt",
        "sed -e 's/old/new/' file.txt",
        "perl -ne 'print' file.txt",
        "perl -pe 's/old/new/' file.txt",
    ],
)
def test_check_allows_non_in_place_edits(
    guardrail: BashGuardrail,
    command: str,
) -> None:
    guardrail.check(make_tool_call(command))


@pytest.mark.parametrize(
    "command",
    [
        "echo 'hello world'",
        "grep 'some pattern' file.txt",
        "python -c 'print(1)'",
    ],
)
def test_check_allows_arguments_without_forbidden_tokens(
    guardrail: BashGuardrail,
    command: str,
) -> None:
    guardrail.check(make_tool_call(command))


@pytest.mark.parametrize(
    "command",
    [
        "echo 'git clone'",
        "echo 'curl -o file'",
        "echo 'sed -i'",
    ],
)
def test_check_allows_forbidden_command_names_inside_arguments(
    guardrail: BashGuardrail,
    command: str,
) -> None:
    guardrail.check(make_tool_call(command))


@pytest.mark.parametrize(
    "command",
    [
        "echo 'mkdir'",
        "grep 'touch' file.txt",
    ],
)
def test_check_rejects_forbidden_command_names_as_tokens(
    guardrail: BashGuardrail,
    command: str,
) -> None:
    with pytest.raises(ValueError):
        guardrail.check(make_tool_call(command))


@pytest.mark.parametrize(
    "command",
    [
        "ls && mkdir folder",
        "git status && git clone https://example.com/repository.git",
        "ls; touch file.txt",
        "cat file.txt | tee output.txt",
    ],
)
def test_check_rejects_forbidden_commands_in_command_chains(
    guardrail: BashGuardrail,
    command: str,
) -> None:
    with pytest.raises(ValueError):
        guardrail.check(make_tool_call(command))


def test_check_ignores_non_bash_tool(
    guardrail: BashGuardrail,
) -> None:
    tool_call = make_tool_call("mkdir folder", name="read")

    guardrail.check(tool_call)


def test_check_ignores_missing_function(
    guardrail: BashGuardrail,
) -> None:
    guardrail.check({})


def test_check_ignores_missing_function_name(
    guardrail: BashGuardrail,
) -> None:
    guardrail.check({"function": {}})


def test_check_rejects_missing_command(
    guardrail: BashGuardrail,
) -> None:
    tool_call = {
        "function": {
            "name": Tools.BASH,
            "arguments": "{}",
        },
    }

    with pytest.raises(
        ValueError,
        match="Bash tool must provide a command argument",
    ):
        guardrail.check(tool_call)


@pytest.mark.parametrize(
    "arguments",
    [
        '{"command": null}',
        '{"command": 123}',
        '{"command": true}',
        '{"command": []}',
        '{"command": {}}',
    ],
)
def test_check_rejects_invalid_command_type(
    guardrail: BashGuardrail,
    arguments: str,
) -> None:
    tool_call = {
        "function": {
            "name": Tools.BASH,
            "arguments": arguments,
        },
    }

    with pytest.raises(
        ValueError,
        match="Bash tool must provide a command argument",
    ):
        guardrail.check(tool_call)


@pytest.mark.parametrize(
    "arguments",
    [
        "[]",
        '"command"',
        "null",
    ],
)
def test_check_rejects_non_object_arguments(
    guardrail: BashGuardrail,
    arguments: str,
) -> None:
    tool_call = {
        "function": {
            "name": Tools.BASH,
            "arguments": arguments,
        },
    }

    with pytest.raises(AttributeError):
        guardrail.check(tool_call)


def test_check_rejects_invalid_json(
    guardrail: BashGuardrail,
) -> None:
    tool_call = {
        "function": {
            "name": Tools.BASH,
            "arguments": "{invalid json}",
        },
    }

    with pytest.raises(ValueError):
        guardrail.check(tool_call)


def test_check_rejects_invalid_shell_syntax(
    guardrail: BashGuardrail,
) -> None:
    with pytest.raises(ValueError, match="Invalid bash command"):
        guardrail.check(make_tool_call("echo 'unterminated"))


def test_check_rejects_redirection_in_command_chain(
    guardrail: BashGuardrail,
) -> None:
    with pytest.raises(ValueError, match="output redirection is not allowed"):
        guardrail.check(make_tool_call("ls && echo hello > output.txt"))


def test_check_rejects_write_command_in_command_chain(
    guardrail: BashGuardrail,
) -> None:
    with pytest.raises(ValueError, match="is not allowed"):
        guardrail.check(make_tool_call("ls && mkdir folder"))
