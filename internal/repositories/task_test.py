from __future__ import annotations

import asyncio
from pathlib import Path

from internal.repositories.task import TaskRepository


def test_init_creates_tasks_directory(tmp_path: Path) -> None:
    TaskRepository(root=tmp_path)

    assert (tmp_path / "tasks").is_dir()


def test_get_returns_none_when_task_does_not_exist(
    tmp_path: Path,
) -> None:
    async def scenario() -> None:
        repository = TaskRepository(root=tmp_path)

        result = await repository.get("missing")

        assert result is None

    asyncio.run(scenario())


def test_save_creates_task_file(tmp_path: Path) -> None:
    async def scenario() -> None:
        repository = TaskRepository(root=tmp_path)
        content = "# Goal\n\nImplement a feature."

        path = await repository.save("task-1", content)

        assert path == tmp_path / "tasks" / "task-1.md"
        assert path.is_file()
        assert path.read_text(encoding="utf-8") == content

    asyncio.run(scenario())


def test_get_returns_saved_task(tmp_path: Path) -> None:
    async def scenario() -> None:
        repository = TaskRepository(root=tmp_path)
        content = "# Goal\n\nImplement a feature."

        await repository.save("task-1", content)

        result = await repository.get("task-1")

        assert result == content

    asyncio.run(scenario())


def test_save_updates_existing_task(tmp_path: Path) -> None:
    async def scenario() -> None:
        repository = TaskRepository(root=tmp_path)

        await repository.save("task-1", "# Goal\n\nFirst version.")
        updated_content = "# Goal\n\nUpdated version."

        await repository.save("task-1", updated_content)

        assert await repository.get("task-1") == updated_content

    asyncio.run(scenario())


def test_list_returns_tasks_sorted_by_id(tmp_path: Path) -> None:
    async def scenario() -> None:
        repository = TaskRepository(root=tmp_path)

        await repository.save("task-3", "# Task 3")
        await repository.save("task-1", "# Task 1")
        await repository.save("task-2", "# Task 2")

        result = await repository.list()

        assert result == [
            {"id": "task-1", "content": "# Task 1"},
            {"id": "task-2", "content": "# Task 2"},
            {"id": "task-3", "content": "# Task 3"},
        ]

    asyncio.run(scenario())


def test_list_returns_empty_list_when_no_tasks_exist(
    tmp_path: Path,
) -> None:
    async def scenario() -> None:
        repository = TaskRepository(root=tmp_path)

        result = await repository.list()

        assert result == []

    asyncio.run(scenario())


def test_save_preserves_unicode(tmp_path: Path) -> None:
    async def scenario() -> None:
        repository = TaskRepository(root=tmp_path)
        content = "# Цель\n\nРеализовать обработку задач."

        await repository.save("task-1", content)

        assert await repository.get("task-1") == content

    asyncio.run(scenario())


def test_list_ignores_non_markdown_files(tmp_path: Path) -> None:
    async def scenario() -> None:
        repository = TaskRepository(root=tmp_path)

        await repository.save("task-1", "# Task 1")
        (tmp_path / "tasks" / "notes.txt").write_text(
            "Not a task",
            encoding="utf-8",
        )

        result = await repository.list()

        assert result == [
            {"id": "task-1", "content": "# Task 1"},
        ]

    asyncio.run(scenario())


def test_save_returns_path_to_saved_task(tmp_path: Path) -> None:
    async def scenario() -> None:
        repository = TaskRepository(root=tmp_path)

        result = await repository.save("task-1", "# Task 1")

        assert isinstance(result, Path)
        assert result == tmp_path / "tasks" / "task-1.md"

    asyncio.run(scenario())
