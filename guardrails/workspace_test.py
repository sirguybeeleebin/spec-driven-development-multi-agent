from __future__ import annotations

import json
from pathlib import Path

import pytest

from guardrails.workspace import WorkspaceGuardrail


@pytest.fixture
def root(tmp_path: Path) -> Path:
    return tmp_path.resolve()


@pytest.fixture
def guardrail(root: Path) -> WorkspaceGuardrail:
    return WorkspaceGuardrail(root=root)


def tool_call(**arguments: object) -> dict:
    return {
        "function": {
            "arguments": json.dumps(arguments),
        },
    }


def test_init_resolves_root(tmp_path: Path) -> None:
    root = tmp_path / "workspace"
    root.mkdir()

    guardrail = WorkspaceGuardrail(root=root / ".." / "workspace")

    guardrail.check(tool_call(path="file.txt"))


def test_check_allows_path_inside_workspace(
    guardrail: WorkspaceGuardrail,
) -> None:
    guardrail.check(tool_call(path="src/main.py"))


def test_check_allows_absolute_path_inside_workspace(
    root: Path,
    guardrail: WorkspaceGuardrail,
) -> None:
    guardrail.check(tool_call(path=str(root / "src/main.py")))


def test_check_allows_missing_path(
    guardrail: WorkspaceGuardrail,
) -> None:
    guardrail.check(tool_call())


def test_check_allows_non_string_path(
    guardrail: WorkspaceGuardrail,
) -> None:
    guardrail.check(tool_call(path=123))


def test_check_rejects_path_outside_workspace(
    guardrail: WorkspaceGuardrail,
) -> None:
    with pytest.raises(
        ValueError,
        match="outside workspace",
    ):
        guardrail.check(tool_call(path="../outside/file.txt"))


def test_check_rejects_absolute_path_outside_workspace(
    tmp_path: Path,
    guardrail: WorkspaceGuardrail,
) -> None:
    outside = tmp_path.parent / "outside.txt"

    with pytest.raises(
        ValueError,
        match="outside workspace",
    ):
        guardrail.check(tool_call(path=str(outside)))


@pytest.mark.parametrize(
    "path",
    [
        "AGENT.md",
        "AGENT.yaml",
        "tasks",
        "workflows",
        "skills",
        "tasks/task.md",
        "workflows/workflow.yaml",
        "skills/skill.md",
        "src/tasks/main.py",
    ],
)
def test_check_rejects_protected_path(
    guardrail: WorkspaceGuardrail,
    path: str,
) -> None:
    with pytest.raises(
        ValueError,
        match="is protected",
    ):
        guardrail.check(tool_call(path=path))


@pytest.mark.parametrize(
    "path",
    [
        "AGENT.md",
        "AGENT.yaml",
        "tasks",
        "workflows",
        "skills",
    ],
)
def test_check_rejects_protected_absolute_path(
    root: Path,
    guardrail: WorkspaceGuardrail,
    path: str,
) -> None:
    with pytest.raises(
        ValueError,
        match="is protected",
    ):
        guardrail.check(tool_call(path=str(root / path)))


def test_check_allows_similar_unprotected_path(
    guardrail: WorkspaceGuardrail,
) -> None:
    guardrail.check(tool_call(path="my_tasks/task.md"))
    guardrail.check(tool_call(path="skill.md"))
    guardrail.check(tool_call(path="AGENT.md.backup"))


@pytest.mark.parametrize(
    "command",
    [
        "cat AGENT.md",
        "cat AGENT.yaml",
        "ls tasks",
        "cat workflows/workflow.yaml",
        "cat skills/skill.md",
        "echo tasks",
    ],
)
def test_check_rejects_command_with_protected_path(
    guardrail: WorkspaceGuardrail,
    command: str,
) -> None:
    with pytest.raises(
        ValueError,
        match="protected path",
    ):
        guardrail.check(tool_call(command=command))


def test_check_allows_command_without_protected_path(
    guardrail: WorkspaceGuardrail,
) -> None:
    guardrail.check(tool_call(command="ls src"))
    guardrail.check(tool_call(command="cat README.md"))


def test_check_rejects_command_with_protected_path_and_valid_path(
    guardrail: WorkspaceGuardrail,
) -> None:
    with pytest.raises(
        ValueError,
        match="protected path",
    ):
        guardrail.check(
            tool_call(
                command="cat tasks/task.md",
                path="src/main.py",
            ),
        )


def test_check_rejects_path_traversal(
    guardrail: WorkspaceGuardrail,
) -> None:
    with pytest.raises(
        ValueError,
        match="outside workspace",
    ):
        guardrail.check(
            tool_call(path="src/../../outside/file.txt"),
        )


def test_check_rejects_symlink_outside_workspace(
    root: Path,
    guardrail: WorkspaceGuardrail,
    tmp_path: Path,
) -> None:
    outside = tmp_path.parent / "outside"
    outside.mkdir(exist_ok=True)

    symlink = root / "external"
    symlink.symlink_to(outside, target_is_directory=True)

    with pytest.raises(
        ValueError,
        match="outside workspace",
    ):
        guardrail.check(tool_call(path="external/file.txt"))


def test_check_rejects_symlink_to_protected_path(
    root: Path,
    guardrail: WorkspaceGuardrail,
) -> None:
    protected = root / "tasks"
    protected.mkdir()

    symlink = root / "task_link"
    symlink.symlink_to(protected, target_is_directory=True)

    with pytest.raises(
        ValueError,
        match="is protected",
    ):
        guardrail.check(tool_call(path="task_link/task.md"))


def test_check_rejects_invalid_json(
    guardrail: WorkspaceGuardrail,
) -> None:
    with pytest.raises(json.JSONDecodeError):
        guardrail.check(
            {
                "function": {
                    "arguments": "{invalid",
                },
            },
        )


def test_check_allows_missing_function(
    guardrail: WorkspaceGuardrail,
) -> None:
    guardrail.check({})
