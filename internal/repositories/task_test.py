from __future__ import annotations

from pathlib import Path

import pytest

from internal.repositories.task import TaskRepository


@pytest.fixture
def repository(tmp_path: Path) -> TaskRepository:
    return TaskRepository(root=tmp_path)


@pytest.fixture
def markdown() -> str:
    return """# Goal

Implement checkout service.

# Participants

## services.checkout

### Role

target
"""


@pytest.mark.asyncio
async def test_list_returns_empty_list_when_no_tasks_exist(
    repository: TaskRepository,
) -> None:
    result = await repository.list()

    assert result == []
    assert repository.root.is_dir()


@pytest.mark.asyncio
async def test_list_returns_all_tasks_sorted_by_filename(
    repository: TaskRepository,
) -> None:
    repository.root.mkdir(parents=True)

    tasks = {
        "task-3": "# Third task",
        "task-1": "# First task",
        "task-2": "# Second task",
    }

    for task_id, content in tasks.items():
        (repository.root / f"{task_id}.md").write_text(
            content,
            encoding="utf-8",
        )

    result = await repository.list()

    assert result == [
        {"id": "task-1", "markdown": "# First task"},
        {"id": "task-2", "markdown": "# Second task"},
        {"id": "task-3", "markdown": "# Third task"},
    ]


@pytest.mark.asyncio
async def test_list_ignores_non_markdown_files(
    repository: TaskRepository,
) -> None:
    repository.root.mkdir(parents=True)

    (repository.root / "task-1.md").write_text(
        "# Task",
        encoding="utf-8",
    )
    (repository.root / "task-2.tmp").write_text(
        "Temporary file",
        encoding="utf-8",
    )
    (repository.root / "README.txt").write_text(
        "Not a task",
        encoding="utf-8",
    )

    result = await repository.list()

    assert result == [
        {"id": "task-1", "markdown": "# Task"},
    ]


@pytest.mark.asyncio
async def test_get_returns_task(
    repository: TaskRepository,
    markdown: str,
) -> None:
    repository.root.mkdir(parents=True)

    (repository.root / "task-1.md").write_text(
        markdown,
        encoding="utf-8",
    )

    result = await repository.get("task-1")

    assert result == {
        "id": "task-1",
        "markdown": markdown,
    }


@pytest.mark.asyncio
async def test_get_raises_when_task_does_not_exist(
    repository: TaskRepository,
) -> None:
    with pytest.raises(
        ValueError,
        match="Task not found: task-1",
    ):
        await repository.get("task-1")


@pytest.mark.asyncio
async def test_save_creates_task_directory(
    repository: TaskRepository,
    markdown: str,
) -> None:
    await repository.save("task-1", markdown)

    assert repository.root.is_dir()
    assert (repository.root / "task-1.md").is_file()


@pytest.mark.asyncio
async def test_save_persists_markdown(
    repository: TaskRepository,
    markdown: str,
) -> None:
    await repository.save("task-1", markdown)

    path = repository.root / "task-1.md"

    assert path.read_text(encoding="utf-8") == markdown


@pytest.mark.asyncio
async def test_save_preserves_unicode(
    repository: TaskRepository,
) -> None:
    content = "# Цель\n\nСоздать сервис оформления заказа.\n"

    await repository.save("task-1", content)

    path = repository.root / "task-1.md"

    assert path.read_text(encoding="utf-8") == content


@pytest.mark.asyncio
async def test_save_overwrites_existing_task(
    repository: TaskRepository,
) -> None:
    await repository.save("task-1", "# Old task")

    await repository.save("task-1", "# Updated task")

    result = await repository.get("task-1")

    assert result == {
        "id": "task-1",
        "markdown": "# Updated task",
    }


@pytest.mark.asyncio
async def test_save_replaces_temporary_file(
    repository: TaskRepository,
    markdown: str,
) -> None:
    await repository.save("task-1", markdown)

    assert not (repository.root / "task-1.tmp").exists()
    assert (repository.root / "task-1.md").is_file()


@pytest.mark.asyncio
async def test_list_returns_saved_tasks(
    repository: TaskRepository,
    markdown: str,
) -> None:
    await repository.save("task-1", markdown)

    result = await repository.list()

    assert result == [
        {
            "id": "task-1",
            "markdown": markdown,
        },
    ]


@pytest.mark.asyncio
async def test_list_returns_updated_task(
    repository: TaskRepository,
) -> None:
    await repository.save("task-1", "# Old task")
    await repository.save("task-1", "# New task")

    result = await repository.list()

    assert result == [
        {
            "id": "task-1",
            "markdown": "# New task",
        },
    ]


@pytest.mark.asyncio
async def test_list_returns_empty_markdown(
    repository: TaskRepository,
) -> None:
    await repository.save("task-1", "")

    result = await repository.list()

    assert result == [
        {
            "id": "task-1",
            "markdown": "",
        },
    ]


@pytest.mark.asyncio
async def test_get_returns_empty_markdown(
    repository: TaskRepository,
) -> None:
    await repository.save("task-1", "")

    result = await repository.get("task-1")

    assert result == {
        "id": "task-1",
        "markdown": "",
    }
