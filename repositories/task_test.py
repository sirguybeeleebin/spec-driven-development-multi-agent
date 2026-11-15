import asyncio
from pathlib import Path

import pytest

from repositories.task import TaskRepository


def test_init_sets_root(tmp_path: Path) -> None:
    repository = TaskRepository(tmp_path)

    assert repository.root == tmp_path / "data" / "tasks"


def test_list_creates_tasks_directory(tmp_path: Path) -> None:
    repository = TaskRepository(tmp_path)

    assert asyncio.run(repository.list()) == []
    assert repository.root.is_dir()


def test_list_returns_tasks(tmp_path: Path) -> None:
    tasks = tmp_path / "data" / "tasks"
    tasks.mkdir(parents=True)

    (tasks / "task-1.md").write_text(
        "# Task 1\n\nFirst task.",
        encoding="utf-8",
    )
    (tasks / "task-2.md").write_text(
        "# Task 2\n\nSecond task.",
        encoding="utf-8",
    )

    repository = TaskRepository(tmp_path)

    assert asyncio.run(repository.list()) == [
        {
            "id": "task-1",
            "markdown": "# Task 1\n\nFirst task.",
        },
        {
            "id": "task-2",
            "markdown": "# Task 2\n\nSecond task.",
        },
    ]


def test_list_returns_tasks_in_sorted_order(tmp_path: Path) -> None:
    tasks = tmp_path / "data" / "tasks"
    tasks.mkdir(parents=True)

    for task_id in ["task-3", "task-1", "task-2"]:
        (tasks / f"{task_id}.md").write_text(
            f"# {task_id}",
            encoding="utf-8",
        )

    repository = TaskRepository(tmp_path)

    assert [task["id"] for task in asyncio.run(repository.list())] == ["task-1", "task-2", "task-3"]


def test_list_ignores_non_markdown_files(tmp_path: Path) -> None:
    tasks = tmp_path / "data" / "tasks"
    tasks.mkdir(parents=True)

    (tasks / "task-1.md").write_text(
        "# Task 1",
        encoding="utf-8",
    )
    (tasks / "task-2.json").write_text(
        '{"name": "Task 2"}',
        encoding="utf-8",
    )
    (tasks / "README.txt").write_text(
        "Tasks",
        encoding="utf-8",
    )

    repository = TaskRepository(tmp_path)

    assert asyncio.run(repository.list()) == [
        {
            "id": "task-1",
            "markdown": "# Task 1",
        },
    ]


def test_list_returns_empty_markdown(tmp_path: Path) -> None:
    tasks = tmp_path / "data" / "tasks"
    tasks.mkdir(parents=True)
    (tasks / "empty.md").write_text("", encoding="utf-8")

    repository = TaskRepository(tmp_path)

    assert asyncio.run(repository.list()) == [
        {
            "id": "empty",
            "markdown": "",
        },
    ]


def test_list_reads_utf8_markdown(tmp_path: Path) -> None:
    tasks = tmp_path / "data" / "tasks"
    tasks.mkdir(parents=True)
    content = "# Задача\n\nОписание на русском языке."
    (tasks / "task.md").write_text(content, encoding="utf-8")

    repository = TaskRepository(tmp_path)

    assert asyncio.run(repository.list()) == [
        {
            "id": "task",
            "markdown": content,
        },
    ]


def test_get_returns_task(tmp_path: Path) -> None:
    tasks = tmp_path / "data" / "tasks"
    tasks.mkdir(parents=True)
    content = "# User Management\n\nImplement user management."
    (tasks / "user-management.md").write_text(
        content,
        encoding="utf-8",
    )

    repository = TaskRepository(tmp_path)

    assert asyncio.run(repository.get("user-management")) == {
        "id": "user-management",
        "markdown": content,
    }


def test_get_returns_utf8_markdown(tmp_path: Path) -> None:
    tasks = tmp_path / "data" / "tasks"
    tasks.mkdir(parents=True)
    content = "# Управление пользователями\n\nСоздать пользователей."
    (tasks / "users.md").write_text(content, encoding="utf-8")

    repository = TaskRepository(tmp_path)

    assert asyncio.run(repository.get("users")) == {
        "id": "users",
        "markdown": content,
    }


def test_get_returns_empty_markdown(tmp_path: Path) -> None:
    tasks = tmp_path / "data" / "tasks"
    tasks.mkdir(parents=True)
    (tasks / "empty.md").write_text("", encoding="utf-8")

    repository = TaskRepository(tmp_path)

    assert asyncio.run(repository.get("empty")) == {
        "id": "empty",
        "markdown": "",
    }


def test_get_raises_value_error_when_task_does_not_exist(
    tmp_path: Path,
) -> None:
    repository = TaskRepository(tmp_path)

    with pytest.raises(ValueError, match="Task not found: missing"):
        asyncio.run(repository.get("missing"))


def test_save_creates_tasks_directory(tmp_path: Path) -> None:
    repository = TaskRepository(tmp_path)

    asyncio.run(repository.save("task-1", "# Task 1"))

    assert repository.root.is_dir()
    assert (repository.root / "task-1.md").read_text(
        encoding="utf-8",
    ) == "# Task 1"


def test_save_writes_markdown(tmp_path: Path) -> None:
    repository = TaskRepository(tmp_path)
    content = "# User Management\n\nImplement user management."

    asyncio.run(repository.save("users", content))

    assert (repository.root / "users.md").read_text(
        encoding="utf-8",
    ) == content


def test_save_writes_utf8_markdown(tmp_path: Path) -> None:
    repository = TaskRepository(tmp_path)
    content = "# Управление пользователями\n\nСоздать пользователей."

    asyncio.run(repository.save("users", content))

    assert (repository.root / "users.md").read_text(
        encoding="utf-8",
    ) == content


def test_save_writes_empty_markdown(tmp_path: Path) -> None:
    repository = TaskRepository(tmp_path)

    asyncio.run(repository.save("empty", ""))

    assert (repository.root / "empty.md").read_text(
        encoding="utf-8",
    ) == ""


def test_save_replaces_existing_task(tmp_path: Path) -> None:
    repository = TaskRepository(tmp_path)

    asyncio.run(repository.save("task-1", "# Original"))
    asyncio.run(repository.save("task-1", "# Updated"))

    assert (repository.root / "task-1.md").read_text(
        encoding="utf-8",
    ) == "# Updated"


def test_save_does_not_change_other_tasks(tmp_path: Path) -> None:
    repository = TaskRepository(tmp_path)

    asyncio.run(repository.save("task-1", "# Task 1"))
    asyncio.run(repository.save("task-2", "# Task 2"))
    asyncio.run(repository.save("task-1", "# Updated Task 1"))

    assert (repository.root / "task-1.md").read_text(
        encoding="utf-8",
    ) == "# Updated Task 1"
    assert (repository.root / "task-2.md").read_text(
        encoding="utf-8",
    ) == "# Task 2"


def test_save_replaces_existing_temporary_file(
    tmp_path: Path,
) -> None:
    repository = TaskRepository(tmp_path)
    repository.root.mkdir(parents=True)

    temporary_path = repository.root / "task-1.tmp"
    temporary_path.write_text("Old temporary content", encoding="utf-8")

    asyncio.run(repository.save("task-1", "# New task"))

    assert (repository.root / "task-1.md").read_text(
        encoding="utf-8",
    ) == "# New task"
    assert not temporary_path.exists()


def test_get_returns_saved_task(tmp_path: Path) -> None:
    repository = TaskRepository(tmp_path)
    content = "# Task\n\nSaved task."

    asyncio.run(repository.save("task-1", content))

    assert asyncio.run(repository.get("task-1")) == {
        "id": "task-1",
        "markdown": content,
    }


def test_list_returns_saved_tasks(tmp_path: Path) -> None:
    repository = TaskRepository(tmp_path)

    asyncio.run(repository.save("task-2", "# Task 2"))
    asyncio.run(repository.save("task-1", "# Task 1"))

    assert asyncio.run(repository.list()) == [
        {
            "id": "task-1",
            "markdown": "# Task 1",
        },
        {
            "id": "task-2",
            "markdown": "# Task 2",
        },
    ]
