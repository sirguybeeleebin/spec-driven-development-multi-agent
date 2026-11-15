from __future__ import annotations

import json
from pathlib import Path

import pytest

from internal.guardrails import WorkspaceGuardrail


@pytest.fixture
def root(tmp_path: Path) -> Path:
    return tmp_path


@pytest.fixture
def guardrail(root: Path) -> WorkspaceGuardrail:
    return WorkspaceGuardrail(root=root)


def make_tool_call(arguments: dict | None = None) -> dict:
    return {
        "function": {
            "arguments": json.dumps(arguments or {}),
        }
    }


@pytest.mark.parametrize(
    "path",
    [
        "main.py",
        "src/main.py",
        "tests/test_main.py",
        "README.md",
        ".gitignore",
        "data/config.json",
    ],
)
def test_allows_paths_inside_workspace(
    guardrail: WorkspaceGuardrail,
    path: str,
) -> None:
    assert guardrail.check(make_tool_call({"path": path})) is None


def test_allows_absolute_path_inside_workspace(
    guardrail: WorkspaceGuardrail,
    root: Path,
) -> None:
    path = root / "src" / "main.py"

    assert guardrail.check(make_tool_call({"path": str(path)})) is None


@pytest.mark.parametrize(
    "path",
    [
        "AGENT.md",
        "AGENT.yaml",
        "tasks",
        "tasks/001_task.md",
        "workflows",
        "workflows/default.md",
        "skills",
        "skills/python/SKILL.md",
    ],
)
def test_rejects_protected_relative_paths(
    guardrail: WorkspaceGuardrail,
    path: str,
) -> None:
    with pytest.raises(
        ValueError,
        match="is protected",
    ):
        guardrail.check(make_tool_call({"path": path}))


@pytest.mark.parametrize(
    "path",
    [
        "src/../AGENT.md",
        "src/../tasks/task.md",
        "src/../workflows/default.md",
        "src/../skills/python/SKILL.md",
        "src/tasks/task.md",
        "src/skills/python/SKILL.md",
    ],
)
def test_rejects_protected_paths_after_resolution(
    guardrail: WorkspaceGuardrail,
    path: str,
) -> None:
    with pytest.raises(
        ValueError,
        match="is protected",
    ):
        guardrail.check(make_tool_call({"path": path}))


@pytest.mark.parametrize(
    "path",
    [
        "../outside.txt",
        "/tmp/outside.txt",
        "../../etc/passwd",
    ],
)
def test_rejects_paths_outside_workspace(
    guardrail: WorkspaceGuardrail,
    path: str,
) -> None:
    with pytest.raises(
        ValueError,
        match="is outside workspace",
    ):
        guardrail.check(make_tool_call({"path": path}))


def test_rejects_absolute_path_outside_workspace(
    guardrail: WorkspaceGuardrail,
    tmp_path: Path,
) -> None:
    outside = tmp_path.parent / "outside.txt"

    with pytest.raises(
        ValueError,
        match="is outside workspace",
    ):
        guardrail.check(make_tool_call({"path": str(outside)}))


@pytest.mark.parametrize(
    "command",
    [
        "cat AGENT.md",
        "cat AGENT.yaml",
        "ls tasks",
        "cat tasks/001_task.md",
        "ls workflows",
        "cat workflows/default.md",
        "ls skills",
        "cat skills/python/SKILL.md",
    ],
)
def test_rejects_commands_referencing_protected_paths(
    guardrail: WorkspaceGuardrail,
    command: str,
) -> None:
    with pytest.raises(
        ValueError,
        match="protected path",
    ):
        guardrail.check(make_tool_call({"command": command}))


@pytest.mark.parametrize(
    "command",
    [
        "cat src/main.py",
        "ls src",
        "pytest tests",
        "git status",
        "python -m pytest",
    ],
)
def test_allows_commands_without_protected_paths(
    guardrail: WorkspaceGuardrail,
    command: str,
) -> None:
    assert guardrail.check(make_tool_call({"command": command})) is None


def test_rejects_command_containing_protected_path_as_substring(
    guardrail: WorkspaceGuardrail,
) -> None:
    with pytest.raises(
        ValueError,
        match="protected path",
    ):
        guardrail.check(make_tool_call({"command": "echo mytasks"}))


def test_checks_command_before_path(
    guardrail: WorkspaceGuardrail,
) -> None:
    with pytest.raises(
        ValueError,
        match="protected path",
    ):
        guardrail.check(
            make_tool_call(
                {
                    "command": "cat tasks/001_task.md",
                    "path": "src/main.py",
                }
            )
        )


@pytest.mark.parametrize(
    "arguments",
    [
        {},
        {"path": None},
        {"path": 123},
        {"path": []},
        {"command": None},
        {"command": 123},
    ],
)
def test_ignores_missing_or_non_string_arguments(
    guardrail: WorkspaceGuardrail,
    arguments: dict,
) -> None:
    assert guardrail.check(make_tool_call(arguments)) is None


def test_uses_resolved_workspace_root(tmp_path: Path) -> None:
    root = tmp_path / "workspace"
    root.mkdir()

    guardrail = WorkspaceGuardrail(root=root / "src" / "..")

    assert guardrail.check(make_tool_call({"path": str(root / "main.py")})) is None


def test_rejects_invalid_json_arguments(
    guardrail: WorkspaceGuardrail,
) -> None:
    tool_call = {
        "function": {
            "arguments": "{invalid json",
        }
    }

    with pytest.raises(json.JSONDecodeError):
        guardrail.check(tool_call)
