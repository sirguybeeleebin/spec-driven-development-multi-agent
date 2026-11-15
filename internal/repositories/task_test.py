from __future__ import annotations

import asyncio
import json
from pathlib import Path

import pytest

from internal.repositories.task import TaskRepository


def test_list_returns_empty_when_directory_does_not_exist(
    tmp_path: Path,
) -> None:
    repository = TaskRepository(tmp_path)

    assert asyncio.run(repository.list()) == []


def test_save_creates_tasks_directory(tmp_path: Path) -> None:
    repository = TaskRepository(tmp_path)

    asyncio.run(repository.save("task-1", {"goal": "Build a service"}))

    assert repository.path.is_dir()


def test_save_creates_json_file(tmp_path: Path) -> None:
    repository = TaskRepository(tmp_path)
    data = {"id": "task-1", "goal": "Build a service"}

    asyncio.run(repository.save("task-1", data))

    task_file = tmp_path / "tasks" / "task-1.json"

    assert task_file.is_file()
    assert json.loads(task_file.read_text(encoding="utf-8")) == data


def test_save_preserves_unicode(tmp_path: Path) -> None:
    repository = TaskRepository(tmp_path)
    data = {
        "goal": "Создать сервис",
        "description": "Обработка заказов",
    }

    asyncio.run(repository.save("task-1", data))

    content = (tmp_path / "tasks" / "task-1.json").read_text(
        encoding="utf-8",
    )

    assert "Создать сервис" in content
    assert "Обработка заказов" in content
    assert json.loads(content) == data


def test_save_formats_json_with_indentation(tmp_path: Path) -> None:
    repository = TaskRepository(tmp_path)
    data = {
        "id": "task-1",
        "goal": "Build a service",
        "participants": ["CheckoutService", "OrderRepository"],
    }

    asyncio.run(repository.save("task-1", data))

    content = (tmp_path / "tasks" / "task-1.json").read_text(
        encoding="utf-8",
    )

    assert content == json.dumps(
        data,
        ensure_ascii=False,
        indent=4,
    )


def test_save_overwrites_existing_task(tmp_path: Path) -> None:
    repository = TaskRepository(tmp_path)

    asyncio.run(repository.save("task-1", {"status": "PENDING"}))
    asyncio.run(repository.save("task-1", {"status": "COMPLETED"}))

    assert asyncio.run(repository.get("task-1")) == {
        "status": "COMPLETED",
    }


def test_get_returns_saved_task(tmp_path: Path) -> None:
    repository = TaskRepository(tmp_path)
    data = {
        "id": "task-1",
        "goal": "Build a checkout service",
        "participants": [
            {"fqn": "CheckoutService"},
            {"fqn": "OrderRepository"},
        ],
    }

    asyncio.run(repository.save("task-1", data))

    assert asyncio.run(repository.get("task-1")) == data


def test_list_returns_all_tasks(tmp_path: Path) -> None:
    repository = TaskRepository(tmp_path)
    tasks = {
        "task-1": {"id": "task-1", "goal": "First task"},
        "task-2": {"id": "task-2", "goal": "Second task"},
        "task-3": {"id": "task-3", "goal": "Third task"},
    }

    for task_id, data in tasks.items():
        asyncio.run(repository.save(task_id, data))

    result = asyncio.run(repository.list())

    assert result == list(tasks.values())


def test_list_returns_tasks_in_sorted_filename_order(
    tmp_path: Path,
) -> None:
    repository = TaskRepository(tmp_path)

    asyncio.run(repository.save("task-3", {"id": "task-3"}))
    asyncio.run(repository.save("task-1", {"id": "task-1"}))
    asyncio.run(repository.save("task-2", {"id": "task-2"}))

    result = asyncio.run(repository.list())

    assert result == [
        {"id": "task-1"},
        {"id": "task-2"},
        {"id": "task-3"},
    ]


def test_list_ignores_non_json_files(tmp_path: Path) -> None:
    repository = TaskRepository(tmp_path)

    asyncio.run(repository.save("task-1", {"id": "task-1"}))

    (repository.path / "README.md").write_text(
        "Not a task.",
        encoding="utf-8",
    )
    (repository.path / "task-2.txt").write_text(
        "Not JSON.",
        encoding="utf-8",
    )

    assert asyncio.run(repository.list()) == [
        {"id": "task-1"},
    ]


def test_get_raises_when_task_does_not_exist(tmp_path: Path) -> None:
    repository = TaskRepository(tmp_path)

    with pytest.raises(FileNotFoundError):
        asyncio.run(repository.get("missing"))


def test_get_raises_for_invalid_json(tmp_path: Path) -> None:
    repository = TaskRepository(tmp_path)
    repository.path.mkdir(parents=True)

    (repository.path / "task-1.json").write_text(
        '{"goal": invalid}',
        encoding="utf-8",
    )

    with pytest.raises(json.JSONDecodeError):
        asyncio.run(repository.get("task-1"))


def test_list_raises_when_task_contains_invalid_json(
    tmp_path: Path,
) -> None:
    repository = TaskRepository(tmp_path)
    repository.path.mkdir(parents=True)

    (repository.path / "task-1.json").write_text(
        '{"goal": invalid}',
        encoding="utf-8",
    )

    with pytest.raises(json.JSONDecodeError):
        asyncio.run(repository.list())
