from __future__ import annotations

import json

import pytest

from guardrails.bash import BashGuardrail
from models import Tools


@pytest.fixture
def guardrail() -> BashGuardrail:
    return BashGuardrail()


def tool_call(
    command: str,
    name: str = Tools.BASH,
) -> dict:
    return {
        "function": {
            "name": name,
            "arguments": json.dumps({"command": command}),
        },
    }


def test_check_allows_read_command(guardrail: BashGuardrail) -> None:
    guardrail.check(tool_call("ls -la"))


def test_check_allows_non_bash_tool(guardrail: BashGuardrail) -> None:
    guardrail.check(tool_call("mkdir test", name="read_file"))


def test_check_rejects_missing_command(
    guardrail: BashGuardrail,
) -> None:
    with pytest.raises(
        ValueError,
        match="Bash tool must provide a command argument",
    ):
        guardrail.check(
            {
                "function": {
                    "name": Tools.BASH,
                    "arguments": "{}",
                },
            },
        )


@pytest.mark.parametrize(
    "arguments",
    [
        {},
        {"command": None},
        {"command": 123},
        {"command": ["ls"]},
    ],
)
def test_check_rejects_invalid_command(
    guardrail: BashGuardrail,
    arguments: dict,
) -> None:
    with pytest.raises(
        ValueError,
        match="Bash tool must provide a command argument",
    ):
        guardrail.check(
            {
                "function": {
                    "name": Tools.BASH,
                    "arguments": json.dumps(arguments),
                },
            },
        )


def test_check_rejects_invalid_json(
    guardrail: BashGuardrail,
) -> None:
    with pytest.raises(json.JSONDecodeError):
        guardrail.check(
            {
                "function": {
                    "name": Tools.BASH,
                    "arguments": "{invalid",
                },
            },
        )


def test_check_rejects_invalid_shell_syntax(
    guardrail: BashGuardrail,
) -> None:
    with pytest.raises(ValueError, match="Invalid bash command"):
        guardrail.check(tool_call("'unterminated"))


@pytest.mark.parametrize(
    "command",
    [
        "echo hello > output.txt",
        "cat < input.txt",
        "echo hello >> output.txt",
        "command 2> error.log",
        "command 2>> error.log",
    ],
)
def test_check_rejects_redirection(
    guardrail: BashGuardrail,
    command: str,
) -> None:
    with pytest.raises(
        ValueError,
        match="output redirection is not allowed",
    ):
        guardrail.check(tool_call(command))


@pytest.mark.parametrize(
    "command",
    [
        "mkdir test",
        "touch file.txt",
        "cp source.txt target.txt",
        "mv source.txt target.txt",
        "install source.txt target.txt",
        "ln -s source target",
        "mktemp",
        "truncate -s 0 file.txt",
        "dd if=/dev/zero of=file.txt",
        "tee file.txt",
        "echo hello | tee output.txt",
        "mknod device",
        "mkfifo pipe",
    ],
)
def test_check_rejects_write_commands(
    guardrail: BashGuardrail,
    command: str,
) -> None:
    with pytest.raises(ValueError, match="is not allowed"):
        guardrail.check(tool_call(command))


@pytest.mark.parametrize(
    "command",
    [
        "git clone https://example.com/repo.git",
        "git worktree add ../branch",
        "/usr/bin/git clone https://example.com/repo.git",
        "git worktree",
    ],
)
def test_check_rejects_git_clone_and_worktree(
    guardrail: BashGuardrail,
    command: str,
) -> None:
    with pytest.raises(ValueError, match="git"):
        guardrail.check(tool_call(command))


def test_check_allows_other_git_commands(
    guardrail: BashGuardrail,
) -> None:
    guardrail.check(tool_call("git status"))
    guardrail.check(tool_call("git diff"))
    guardrail.check(tool_call("git log --oneline"))


@pytest.mark.parametrize(
    "command",
    [
        "curl https://example.com -o file.txt",
        "curl -O https://example.com/file.txt",
        "curl --output file.txt https://example.com",
        "curl --output=file.txt https://example.com",
        "wget -O file.txt https://example.com",
        "wget --output-document file.txt https://example.com",
        "wget --output-document=file.txt https://example.com",
    ],
)
def test_check_rejects_download_output_options(
    guardrail: BashGuardrail,
    command: str,
) -> None:
    with pytest.raises(
        ValueError,
        match="output options are not allowed",
    ):
        guardrail.check(tool_call(command))


def test_check_allows_curl_without_output_option(
    guardrail: BashGuardrail,
) -> None:
    guardrail.check(tool_call("curl https://example.com"))
    guardrail.check(tool_call("wget https://example.com"))


@pytest.mark.parametrize(
    "command",
    [
        "sed -i 's/foo/bar/' file.txt",
        "sed -i.bak 's/foo/bar/' file.txt",
        "sed --in-place 's/foo/bar/' file.txt",
        "sed --in-place=.bak 's/foo/bar/' file.txt",
        "perl -i -pe 's/foo/bar/' file.txt",
        "perl -pi -e 's/foo/bar/' file.txt",
    ],
)
def test_check_rejects_in_place_edits(
    guardrail: BashGuardrail,
    command: str,
) -> None:
    with pytest.raises(ValueError, match="-i"):
        guardrail.check(tool_call(command))


def test_check_allows_sed_without_in_place(
    guardrail: BashGuardrail,
) -> None:
    guardrail.check(tool_call("sed 's/foo/bar/' file.txt"))


def test_check_allows_perl_without_in_place(
    guardrail: BashGuardrail,
) -> None:
    guardrail.check(tool_call("perl -pe 's/foo/bar/' file.txt"))


def test_check_rejects_write_command_after_pipe(
    guardrail: BashGuardrail,
) -> None:
    with pytest.raises(ValueError, match="tee"):
        guardrail.check(tool_call("echo hello | tee output.txt"))


def test_check_rejects_write_command_after_command_separator(
    guardrail: BashGuardrail,
) -> None:
    with pytest.raises(ValueError, match="touch"):
        guardrail.check(tool_call("ls && touch file.txt"))


def test_check_rejects_write_command_with_absolute_path(
    guardrail: BashGuardrail,
) -> None:
    with pytest.raises(ValueError, match="mkdir"):
        guardrail.check(tool_call("/usr/bin/mkdir test"))
