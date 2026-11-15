from __future__ import annotations

import asyncio
import json
from pathlib import Path

from internal.repositories.task_section import TaskSectionRepository


def test_init_creates_task_sections_directory(tmp_path: Path) -> None:
    TaskSectionRepository(root=tmp_path)

    assert (tmp_path / "task_sections").is_dir()


def test_get_returns_none_when_section_does_not_exist(
    tmp_path: Path,
) -> None:
    async def scenario() -> None:
        repository = TaskSectionRepository(root=tmp_path)

        result = await repository.get("task-1", "goal")

        assert result is None

    asyncio.run(scenario())


def test_save_creates_section_file(tmp_path: Path) -> None:
    async def scenario() -> None:
        repository = TaskSectionRepository(root=tmp_path)
        data = {
            "items": [
                {"id": "item-1", "content": "Implement feature"},
            ],
            "version": 1,
        }

        await repository.save("task-1", "goal", data)

        path = tmp_path / "task_sections" / "task-1" / "goal.json"

        assert path.is_file()
        assert json.loads(path.read_text(encoding="utf-8")) == data

    asyncio.run(scenario())


def test_get_returns_saved_section(tmp_path: Path) -> None:
    async def scenario() -> None:
        repository = TaskSectionRepository(root=tmp_path)
        data = {
            "items": [
                {"id": "item-1", "content": "Implement feature"},
            ],
            "version": 1,
        }

        await repository.save("task-1", "goal", data)

        result = await repository.get("task-1", "goal")

        assert result == data

    asyncio.run(scenario())


def test_save_updates_existing_section(tmp_path: Path) -> None:
    async def scenario() -> None:
        repository = TaskSectionRepository(root=tmp_path)
        initial_data = {
            "items": [{"id": "item-1", "content": "First version"}],
            "version": 1,
        }
        updated_data = {
            "items": [{"id": "item-1", "content": "Updated version"}],
            "version": 2,
        }

        await repository.save("task-1", "goal", initial_data)
        await repository.save("task-1", "goal", updated_data)

        result = await repository.get("task-1", "goal")

        assert result == updated_data

    asyncio.run(scenario())


def test_save_preserves_unicode(tmp_path: Path) -> None:
    async def scenario() -> None:
        repository = TaskSectionRepository(root=tmp_path)
        data = {"description": "Реализовать обработку задач"}

        await repository.save("task-1", "goal", data)

        path = tmp_path / "task_sections" / "task-1" / "goal.json"

        assert "Реализовать обработку задач" in path.read_text(
            encoding="utf-8",
        )
        assert await repository.get("task-1", "goal") == data

    asyncio.run(scenario())


def test_save_creates_separate_files_for_different_sections(
    tmp_path: Path,
) -> None:
    async def scenario() -> None:
        repository = TaskSectionRepository(root=tmp_path)
        goal = {"content": "Implement feature"}
        participants = {"items": ["Developer", "Tester"]}

        await repository.save("task-1", "goal", goal)
        await repository.save("task-1", "participants", participants)

        assert await repository.get("task-1", "goal") == goal
        assert await repository.get("task-1", "participants") == participants

    asyncio.run(scenario())


def test_save_creates_separate_directories_for_different_tasks(
    tmp_path: Path,
) -> None:
    async def scenario() -> None:
        repository = TaskSectionRepository(root=tmp_path)
        task_1_data = {"content": "Task 1"}
        task_2_data = {"content": "Task 2"}

        await repository.save("task-1", "goal", task_1_data)
        await repository.save("task-2", "goal", task_2_data)

        assert await repository.get("task-1", "goal") == task_1_data
        assert await repository.get("task-2", "goal") == task_2_data

    asyncio.run(scenario())
