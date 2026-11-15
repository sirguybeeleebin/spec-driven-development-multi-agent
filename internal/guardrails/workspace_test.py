import json

import pytest

from internal.guardrails.workspace import WorkspaceGuardrail


@pytest.fixture
def root(tmp_path):
    return tmp_path


@pytest.fixture
def guardrail(root):
    return WorkspaceGuardrail(root=root)


def make_tool_call(*, path=None, command=None):
    arguments = {}

    if path is not None:
        arguments["path"] = path

    if command is not None:
        arguments["command"] = command

    return {
        "function": {
            "arguments": json.dumps(arguments),
        }
    }


def test_check_allows_path_inside_workspace(guardrail, root):
    target = root / "src" / "main.py"

    guardrail.check(tool_call=make_tool_call(path="src/main.py"))

    assert not target.exists()


def test_check_allows_absolute_path_inside_workspace(guardrail, root):
    target = root / "src" / "main.py"

    guardrail.check(tool_call=make_tool_call(path=str(target)))


def test_check_allows_missing_path(guardrail):
    guardrail.check(tool_call=make_tool_call())


@pytest.mark.parametrize(
    "path",
    [
        "../outside.txt",
        "/tmp/outside.txt",
    ],
)
def test_check_rejects_path_outside_workspace(guardrail, path):
    with pytest.raises(
        ValueError,
        match="is outside workspace",
    ):
        guardrail.check(tool_call=make_tool_call(path=path))


@pytest.mark.parametrize(
    "path",
    [
        "AGENT.md",
        "AGENT.yaml",
        "tasks",
        "tasks/001_example.md",
        "workflows",
        "workflows/example.md",
        "skills",
        "skills/example/SKILL.md",
    ],
)
def test_check_rejects_protected_relative_path(guardrail, path):
    with pytest.raises(
        ValueError,
        match="is protected",
    ):
        guardrail.check(tool_call=make_tool_call(path=path))


@pytest.mark.parametrize(
    "path",
    [
        "src/../AGENT.md",
        "src/../tasks/001_example.md",
        "src/../workflows/example.md",
        "src/../skills/example/SKILL.md",
    ],
)
def test_check_rejects_normalized_protected_path(guardrail, path):
    with pytest.raises(
        ValueError,
        match="is protected",
    ):
        guardrail.check(tool_call=make_tool_call(path=path))


@pytest.mark.parametrize(
    "command",
    [
        "cat AGENT.md",
        "cat AGENT.yaml",
        "mkdir tasks",
        "cat tasks/001_example.md",
        "cat workflows/example.md",
        "cat skills/example/SKILL.md",
    ],
)
def test_check_rejects_command_with_protected_path(guardrail, command):
    with pytest.raises(
        ValueError,
        match="protected path",
    ):
        guardrail.check(tool_call=make_tool_call(command=command))


def test_check_allows_command_without_protected_path(guardrail):
    guardrail.check(tool_call=make_tool_call(command="cat README.md"))


def test_check_ignores_non_string_path(guardrail):
    tool_call = {
        "function": {
            "arguments": json.dumps({"path": 123}),
        }
    }

    guardrail.check(tool_call=tool_call)


def test_check_rejects_path_through_symlink(guardrail, root, tmp_path):
    outside = tmp_path.parent / "outside"
    outside.mkdir()

    link = root / "external"
    link.symlink_to(outside, target_is_directory=True)

    with pytest.raises(
        ValueError,
        match="is outside workspace",
    ):
        guardrail.check(tool_call=make_tool_call(path="external/file.txt"))


def test_check_propagates_invalid_json(guardrail):
    tool_call = {
        "function": {
            "arguments": "{invalid json",
        }
    }

    with pytest.raises(json.JSONDecodeError):
        guardrail.check(tool_call=tool_call)
