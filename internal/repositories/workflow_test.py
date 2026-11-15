from __future__ import annotations

from pathlib import Path

import pytest

from internal.repositories.workflow import WorkflowRepository


@pytest.fixture
def repository(tmp_path: Path) -> WorkflowRepository:
    return WorkflowRepository(tmp_path)


@pytest.fixture
def workflow() -> str:
    return """# Example workflow

## Goal

Complete the workflow.

## Tasks

- task-1: First task
"""


@pytest.mark.asyncio
async def test_list_returns_empty_list_when_repository_is_empty(
    repository: WorkflowRepository,
) -> None:
    assert await repository.list() == []


@pytest.mark.asyncio
async def test_list_creates_workflows_directory(
    repository: WorkflowRepository,
) -> None:
    await repository.list()

    assert repository.root.is_dir()


@pytest.mark.asyncio
async def test_list_returns_saved_workflows(
    repository: WorkflowRepository,
    workflow: str,
) -> None:
    second_workflow = """# Second workflow

Second workflow description.
"""

    await repository.save("workflow-2", second_workflow)
    await repository.save("workflow-1", workflow)

    assert await repository.list() == [
        {
            "id": "workflow-1",
            "markdown": workflow,
        },
        {
            "id": "workflow-2",
            "markdown": second_workflow,
        },
    ]


@pytest.mark.asyncio
async def test_list_returns_only_markdown_files(
    repository: WorkflowRepository,
    workflow: str,
) -> None:
    await repository.save("workflow-1", workflow)

    (repository.root / "notes.txt").write_text(
        "Not a workflow",
        encoding="utf-8",
    )

    assert await repository.list() == [
        {
            "id": "workflow-1",
            "markdown": workflow,
        },
    ]


@pytest.mark.asyncio
async def test_get_raises_error_when_workflow_does_not_exist(
    repository: WorkflowRepository,
) -> None:
    with pytest.raises(
        ValueError,
        match="Workflow not found: workflow-1",
    ):
        await repository.get("workflow-1")


@pytest.mark.asyncio
async def test_get_returns_saved_workflow(
    repository: WorkflowRepository,
    workflow: str,
) -> None:
    await repository.save("workflow-1", workflow)

    assert await repository.get("workflow-1") == {
        "id": "workflow-1",
        "markdown": workflow,
    }


@pytest.mark.asyncio
async def test_save_creates_workflows_directory(
    repository: WorkflowRepository,
    workflow: str,
) -> None:
    await repository.save("workflow-1", workflow)

    assert repository.root.is_dir()


@pytest.mark.asyncio
async def test_save_creates_markdown_file(
    repository: WorkflowRepository,
    workflow: str,
) -> None:
    await repository.save("workflow-1", workflow)

    assert (repository.root / "workflow-1.md").is_file()


@pytest.mark.asyncio
async def test_save_overwrites_existing_workflow(
    repository: WorkflowRepository,
    workflow: str,
) -> None:
    await repository.save("workflow-1", workflow)

    updated_workflow = """# Updated workflow

Updated workflow description.
"""

    await repository.save("workflow-1", updated_workflow)

    assert await repository.get("workflow-1") == {
        "id": "workflow-1",
        "markdown": updated_workflow,
    }


@pytest.mark.asyncio
async def test_save_preserves_unicode(
    repository: WorkflowRepository,
) -> None:
    workflow = """# Разработка приложения

Последовательность задач.
"""

    await repository.save("workflow-1", workflow)

    assert await repository.get("workflow-1") == {
        "id": "workflow-1",
        "markdown": workflow,
    }


@pytest.mark.asyncio
async def test_save_does_not_leave_temporary_file(
    repository: WorkflowRepository,
    workflow: str,
) -> None:
    await repository.save("workflow-1", workflow)

    assert not (repository.root / "workflow-1.tmp").exists()


@pytest.mark.asyncio
async def test_repository_uses_data_workflows_directory(
    repository: WorkflowRepository,
) -> None:
    assert repository.root.name == "workflows"
    assert repository.root.parent.name == "data"
