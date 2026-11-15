from __future__ import annotations

import json
from pathlib import Path

import pytest

from internal.guardrails.workspace import WorkspaceGuardrail


@pytest.fixture
def root(tmp_path: Path) -> Path:
    return tmp_path


@pytest.fixture
def guardrail(root: Path) -> WorkspaceGuardrail:
    return WorkspaceGuardrail(root=root)


def make_tool_call(**arguments: object) -> dict:
    return {
        "function": {
            "arguments": json.dumps(arguments),
        },
    }


def test_init_resolves_root(tmp_path: Path) -> None:
    root = tmp_path / "workspace"
    root.mkdir()

    guardrail = WorkspaceGuardrail(root=root / ".." / "workspace")

    assert guardrail._root == root.resolve()


@pytest.mark.parametrize(
    "path",
    [
        "file.txt",
        "src/main.py",
        "internal/guardrails/workspace.py",
        "data/tasks.json",
        "README.md",
        ".",
        "src",
    ],
)
def test_check_allows_unprotected_paths(
    guardrail: WorkspaceGuardrail,
    path: str,
) -> None:
    guardrail.check(make_tool_call(path=path))


@pytest.mark.parametrize(
    "path",
    [
        "AGENT.md",
        "AGENT.yaml",
        "tasks",
        "workflows",
        "skills",
        "tasks/task.md",
        "workflows/workflow.md",
        "skills/example/SKILL.md",
        "src/tasks/file.py",
        "data/skills/example.md",
    ],
)
def test_check_rejects_protected_paths(
    guardrail: WorkspaceGuardrail,
    path: str,
) -> None:
    with pytest.raises(ValueError, match="is protected"):
        guardrail.check(make_tool_call(path=path))


@pytest.mark.parametrize(
    "path",
    [
        "AGENT.md",
        "AGENT.yaml",
        "tasks/task.md",
        "workflows/workflow.md",
        "skills/example/SKILL.md",
    ],
)
def test_check_rejects_absolute_protected_paths(
    guardrail: WorkspaceGuardrail,
    root: Path,
    path: str,
) -> None:
    target = root / path

    with pytest.raises(ValueError, match="is protected"):
        guardrail.check(make_tool_call(path=str(target)))


@pytest.mark.parametrize(
    "path",
    [
        "../outside.txt",
        "../../outside/file.txt",
        "/tmp/outside.txt",
        "/etc/passwd",
    ],
)
def test_check_rejects_paths_outside_workspace(
    guardrail: WorkspaceGuardrail,
    path: str,
) -> None:
    with pytest.raises(ValueError, match="is outside workspace"):
        guardrail.check(make_tool_call(path=path))


def test_check_allows_path_inside_workspace_with_parent_reference(
    guardrail: WorkspaceGuardrail,
) -> None:
    guardrail.check(make_tool_call(path="src/../README.md"))


def test_check_rejects_path_escaping_workspace_with_parent_reference(
    guardrail: WorkspaceGuardrail,
) -> None:
    with pytest.raises(ValueError, match="is outside workspace"):
        guardrail.check(make_tool_call(path="src/../../outside.txt"))


def test_check_rejects_protected_path_with_parent_reference(
    guardrail: WorkspaceGuardrail,
) -> None:
    with pytest.raises(ValueError, match="is protected"):
        guardrail.check(make_tool_call(path="src/../tasks/task.md"))


@pytest.mark.parametrize(
    "command",
    [
        "cat AGENT.md",
        "cat AGENT.yaml",
        "touch tasks/new_task.md",
        "rm workflows/example.md",
        "mkdir skills/example",
        "echo test > AGENT.md",
        "cp source.txt tasks/task.md",
    ],
)
def test_check_rejects_commands_containing_protected_paths(
    guardrail: WorkspaceGuardrail,
    command: str,
) -> None:
    with pytest.raises(
        ValueError,
        match="Workspace operation rejected: protected path",
    ):
        guardrail.check(make_tool_call(command=command))


@pytest.mark.parametrize(
    "command",
    [
        "cat README.md",
        "ls src",
        "pytest internal",
        "python main.py",
        "echo hello",
    ],
)
def test_check_allows_commands_without_protected_paths(
    guardrail: WorkspaceGuardrail,
    command: str,
) -> None:
    guardrail.check(make_tool_call(command=command))


def test_check_rejects_command_containing_protected_path_name(
    guardrail: WorkspaceGuardrail,
) -> None:
    with pytest.raises(ValueError, match="protected path"):
        guardrail.check(make_tool_call(command="echo skills"))


def test_check_ignores_missing_path_and_command(
    guardrail: WorkspaceGuardrail,
) -> None:
    guardrail.check(make_tool_call())


@pytest.mark.parametrize(
    "path",
    [
        None,
        123,
        True,
        [],
        {},
    ],
)
def test_check_ignores_non_string_path(
    guardrail: WorkspaceGuardrail,
    path: object,
) -> None:
    guardrail.check(make_tool_call(path=path))


def test_check_ignores_non_string_command(
    guardrail: WorkspaceGuardrail,
) -> None:
    guardrail.check(make_tool_call(command=123))


def test_check_rejects_symlink_outside_workspace(
    guardrail: WorkspaceGuardrail,
    root: Path,
    tmp_path: Path,
) -> None:
    outside = tmp_path.parent / "outside"
    outside.mkdir()

    link = root / "external"
    link.symlink_to(outside, target_is_directory=True)

    with pytest.raises(ValueError, match="is outside workspace"):
        guardrail.check(make_tool_call(path="external/file.txt"))


def test_check_rejects_symlink_to_protected_path(
    guardrail: WorkspaceGuardrail,
    root: Path,
) -> None:
    protected = root / "tasks"
    protected.mkdir()

    link = root / "task_link"
    link.symlink_to(protected, target_is_directory=True)

    with pytest.raises(ValueError, match="is protected"):
        guardrail.check(make_tool_call(path="task_link/task.md"))


def test_check_allows_symlink_inside_unprotected_workspace(
    guardrail: WorkspaceGuardrail,
    root: Path,
) -> None:
    source = root / "src"
    source.mkdir()

    link = root / "source_link"
    link.symlink_to(source, target_is_directory=True)

    guardrail.check(make_tool_call(path="source_link/main.py"))


def test_check_rejects_invalid_json(
    guardrail: WorkspaceGuardrail,
) -> None:
    tool_call = {
        "function": {
            "arguments": "{invalid json}",
        },
    }

    with pytest.raises(json.JSONDecodeError):
        guardrail.check(tool_call)


@pytest.mark.parametrize(
    "arguments",
    [
        "[]",
        "null",
        '"arguments"',
    ],
)
def test_check_rejects_non_object_arguments(
    guardrail: WorkspaceGuardrail,
    arguments: str,
) -> None:
    tool_call = {
        "function": {
            "arguments": arguments,
        },
    }

    with pytest.raises(AttributeError):
        guardrail.check(tool_call)


def test_check_handles_missing_function(
    guardrail: WorkspaceGuardrail,
) -> None:
    guardrail.check({})
