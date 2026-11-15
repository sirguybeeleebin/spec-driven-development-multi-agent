import json

import pytest

from internal.guardrails.bash import BashGuardrail
from internal.models import Tools


@pytest.fixture
def guardrail():
    return BashGuardrail()


def make_tool_call(command, name=Tools.BASH):
    return {
        "function": {
            "name": name,
            "arguments": json.dumps({"command": command}),
        }
    }


def test_check_allows_safe_command(guardrail):
    guardrail.check(make_tool_call("ls -la"))


def test_check_ignores_other_tools(guardrail):
    tool_call = make_tool_call("touch file.txt", name="read")

    guardrail.check(tool_call)


@pytest.mark.parametrize(
    "arguments",
    [
        {},
        {"command": None},
        {"command": 123},
        {"command": []},
    ],
)
def test_check_rejects_missing_or_invalid_command(guardrail, arguments):
    tool_call = {
        "function": {
            "name": Tools.BASH,
            "arguments": json.dumps(arguments),
        }
    }

    with pytest.raises(
        ValueError,
        match="Bash tool must provide a command argument",
    ):
        guardrail.check(tool_call)


def test_check_propagates_invalid_json(guardrail):
    tool_call = {
        "function": {
            "name": Tools.BASH,
            "arguments": "{invalid json",
        }
    }

    with pytest.raises(json.JSONDecodeError):
        guardrail.check(tool_call)


def test_check_rejects_invalid_command_syntax(guardrail):
    with pytest.raises(ValueError, match="Invalid bash command"):
        guardrail.check(make_tool_call("echo 'unfinished"))


@pytest.mark.parametrize(
    "command",
    [
        "echo hello > output.txt",
        "echo hello >> output.txt",
        "command 2> error.log",
        "command 2>&1",
    ],
)
def test_check_rejects_output_redirection(guardrail, command):
    with pytest.raises(
        ValueError,
        match="output redirection is not allowed",
    ):
        guardrail.check(make_tool_call(command))


@pytest.mark.parametrize(
    "command",
    [
        "mkdir directory",
        "touch file.txt",
        "cp source destination",
        "mv source destination",
        "install source destination",
        "ln source destination",
        "mktemp",
        "truncate -s 0 file.txt",
        "dd if=/dev/zero of=file.txt",
        "tee file.txt",
        "mknod device",
        "mkfifo pipe",
    ],
)
def test_check_rejects_write_commands(guardrail, command):
    with pytest.raises(ValueError, match="is not allowed"):
        guardrail.check(make_tool_call(command))


@pytest.mark.parametrize(
    ("command", "git_command"),
    [
        ("git clone repository", "clone"),
        ("git worktree add directory", "worktree"),
    ],
)
def test_check_rejects_git_write_commands(
    guardrail,
    command,
    git_command,
):
    with pytest.raises(
        ValueError,
        match=f"git {git_command}.*not allowed",
    ):
        guardrail.check(make_tool_call(command))


@pytest.mark.parametrize(
    ("command", "curl_command"),
    [
        ("curl https://example.com -o file.txt", "curl"),
        ("curl https://example.com -O", "curl"),
        ("curl https://example.com --output file.txt", "curl"),
        ("curl https://example.com --output=file.txt", "curl"),
        ("wget https://example.com --output-document file.txt", "wget"),
        ("wget https://example.com --output-document=file.txt", "wget"),
    ],
)
def test_check_rejects_download_output_options(
    guardrail,
    command,
    curl_command,
):
    with pytest.raises(
        ValueError,
        match=f"{curl_command}.*output options are not allowed",
    ):
        guardrail.check(make_tool_call(command))


@pytest.mark.parametrize(
    ("command", "program"),
    [
        ("sed -i 's/old/new/' file.txt", "sed"),
        ("sed --in-place file.txt", "sed"),
        ("sed --in-place=backup file.txt", "sed"),
        ("perl -i -pe 's/old/new/' file.txt", "perl"),
        ("perl -pi -e 's/old/new/' file.txt", "perl"),
    ],
)
def test_check_rejects_in_place_edits(
    guardrail,
    command,
    program,
):
    with pytest.raises(
        ValueError,
        match=f"{program} -i.*not allowed",
    ):
        guardrail.check(make_tool_call(command))


def test_check_accepts_git_read_command(guardrail):
    guardrail.check(make_tool_call("git status"))


def test_check_accepts_curl_without_output_option(guardrail):
    guardrail.check(make_tool_call("curl https://example.com"))


def test_check_accepts_sed_without_in_place_option(guardrail):
    guardrail.check(make_tool_call("sed 's/old/new/' file.txt"))


def test_check_accepts_perl_without_in_place_option(guardrail):
    guardrail.check(make_tool_call("perl -pe 's/old/new/' file.txt"))


def test_check_accepts_command_with_pipe(guardrail):
    guardrail.check(make_tool_call("cat file.txt | grep value"))


def test_check_accepts_command_with_semicolon(guardrail):
    guardrail.check(make_tool_call("echo first; echo second"))


def test_check_accepts_command_with_comment(guardrail):
    guardrail.check(make_tool_call("echo hello # comment"))
