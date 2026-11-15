from __future__ import annotations

import asyncio
from pathlib import Path

from internal.repositories.workflow import WorkflowRepository


def test_init_creates_workflows_directory(tmp_path: Path) -> None:
    WorkflowRepository(root=tmp_path)

    assert (tmp_path / "workflows").is_dir()


def test_get_returns_none_when_workflow_does_not_exist(
    tmp_path: Path,
) -> None:
    async def scenario() -> None:
        repository = WorkflowRepository(root=tmp_path)

        result = await repository.get("missing")

        assert result is None

    asyncio.run(scenario())


def test_save_creates_workflow_file(tmp_path: Path) -> None:
    async def scenario() -> None:
        repository = WorkflowRepository(root=tmp_path)
        content = "# Workflow\n\nRun task A before task B."

        path = await repository.save("workflow-1", content)

        assert path == tmp_path / "workflows" / "workflow-1.md"
        assert path.is_file()
        assert path.read_text(encoding="utf-8") == content

    asyncio.run(scenario())


def test_get_returns_saved_workflow(tmp_path: Path) -> None:
    async def scenario() -> None:
        repository = WorkflowRepository(root=tmp_path)
        content = "# Workflow\n\nRun task A before task B."

        await repository.save("workflow-1", content)

        result = await repository.get("workflow-1")

        assert result == content

    asyncio.run(scenario())


def test_save_updates_existing_workflow(tmp_path: Path) -> None:
    async def scenario() -> None:
        repository = WorkflowRepository(root=tmp_path)

        await repository.save("workflow-1", "# Workflow\n\nFirst version.")
        updated_content = "# Workflow\n\nUpdated version."

        await repository.save("workflow-1", updated_content)

        assert await repository.get("workflow-1") == updated_content

    asyncio.run(scenario())


def test_list_returns_workflows_sorted_by_id(tmp_path: Path) -> None:
    async def scenario() -> None:
        repository = WorkflowRepository(root=tmp_path)

        await repository.save("workflow-3", "# Workflow 3")
        await repository.save("workflow-1", "# Workflow 1")
        await repository.save("workflow-2", "# Workflow 2")

        result = await repository.list()

        assert result == [
            {"id": "workflow-1", "content": "# Workflow 1"},
            {"id": "workflow-2", "content": "# Workflow 2"},
            {"id": "workflow-3", "content": "# Workflow 3"},
        ]

    asyncio.run(scenario())


def test_list_returns_empty_list_when_no_workflows_exist(
    tmp_path: Path,
) -> None:
    async def scenario() -> None:
        repository = WorkflowRepository(root=tmp_path)

        result = await repository.list()

        assert result == []

    asyncio.run(scenario())


def test_save_preserves_unicode(tmp_path: Path) -> None:
    async def scenario() -> None:
        repository = WorkflowRepository(root=tmp_path)
        content = "# Рабочий процесс\n\nСначала выполнить первую задачу."

        await repository.save("workflow-1", content)

        assert await repository.get("workflow-1") == content

    asyncio.run(scenario())


def test_list_ignores_non_markdown_files(tmp_path: Path) -> None:
    async def scenario() -> None:
        repository = WorkflowRepository(root=tmp_path)

        await repository.save("workflow-1", "# Workflow 1")
        (tmp_path / "workflows" / "notes.txt").write_text(
            "Not a workflow",
            encoding="utf-8",
        )

        result = await repository.list()

        assert result == [
            {"id": "workflow-1", "content": "# Workflow 1"},
        ]


def test_save_returns_path_to_saved_workflow(tmp_path: Path) -> None:
    async def scenario() -> None:
        repository = WorkflowRepository(root=tmp_path)

        result = await repository.save("workflow-1", "# Workflow 1")

        assert isinstance(result, Path)
        assert result == tmp_path / "workflows" / "workflow-1.md"

    asyncio.run(scenario())
