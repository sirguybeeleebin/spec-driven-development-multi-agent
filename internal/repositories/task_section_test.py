import json

import pytest

from internal.repositories.task_section import TaskSectionRepository


@pytest.fixture
def repository(tmp_path):
    return TaskSectionRepository(root=tmp_path)


def test_init_creates_task_sections_directory(tmp_path):
    repository = TaskSectionRepository(root=tmp_path)

    assert (tmp_path / "task_sections").is_dir()
    assert repository is not None


def test_get_returns_none_when_section_does_not_exist(repository):
    result = repository.get(
        task_id="001_create_user",
        section="task",
        item_id=0,
    )

    assert result is None


def test_save_creates_file_and_returns_data(repository, tmp_path):
    history = [{"role": "user", "content": "Create a user"}]

    result = repository.save(
        task_id="001_create_user",
        section="task",
        item_id=0,
        content="Create a user",
        history=history,
    )

    expected = {
        "task_id": "001_create_user",
        "section": "task",
        "item_id": 0,
        "content": "Create a user",
        "history": history,
    }

    assert result == expected

    path = tmp_path / "task_sections" / "001_create_user" / "task" / "0.json"

    assert path.exists()
    assert json.loads(path.read_text(encoding="utf-8")) == expected


def test_get_returns_saved_data(repository):
    saved = repository.save(
        task_id="001_create_user",
        section="task",
        item_id=0,
        content="Create a user",
        history=[],
    )

    result = repository.get(
        task_id="001_create_user",
        section="task",
        item_id=0,
    )

    assert result == saved


def test_save_does_not_store_next_field(repository):
    result = repository.save(
        task_id="001_create_user",
        section="participants",
        item_id=0,
        content="UserRepository",
        history=[],
    )

    assert "next" not in result

    saved = repository.get(
        task_id="001_create_user",
        section="participants",
        item_id=0,
    )

    assert "next" not in saved


def test_save_preserves_existing_history(repository):
    history = [
        {"role": "user", "content": "Create a user"},
        {"role": "assistant", "content": "What fields should the user have?"},
    ]

    result = repository.save(
        task_id="001_create_user",
        section="task",
        item_id=0,
        content="Create a user account",
        history=history,
    )

    assert result["history"] == history

    saved = repository.get(
        task_id="001_create_user",
        section="task",
        item_id=0,
    )

    assert saved["history"] == history


def test_save_replaces_existing_history(repository):
    repository.save(
        task_id="001_create_user",
        section="task",
        item_id=0,
        content="First version",
        history=[{"role": "user", "content": "First request"}],
    )

    new_history = [
        {"role": "user", "content": "Updated request"},
        {"role": "assistant", "content": "Updated response"},
    ]

    result = repository.save(
        task_id="001_create_user",
        section="task",
        item_id=0,
        content="Second version",
        history=new_history,
    )

    assert result["content"] == "Second version"
    assert result["history"] == new_history


def test_get_history_returns_empty_list_when_file_does_not_exist(repository):
    result = repository.get_history(
        task_id="001_create_user",
        section="task",
        item_id=0,
    )

    assert result == []


def test_get_history_returns_saved_history(repository):
    history = [
        {"role": "user", "content": "Create a user"},
        {"role": "assistant", "content": "What fields should the user have?"},
    ]

    repository.save(
        task_id="001_create_user",
        section="task",
        item_id=0,
        content="Create a user",
        history=history,
    )

    result = repository.get_history(
        task_id="001_create_user",
        section="task",
        item_id=0,
    )

    assert result == history


def test_items_are_stored_in_separate_files(repository):
    first = repository.save(
        task_id="001_create_user",
        section="participants",
        item_id=0,
        content="First participant",
        history=[],
    )
    second = repository.save(
        task_id="001_create_user",
        section="participants",
        item_id=1,
        content="Second participant",
        history=[],
    )

    assert (
        repository.get(
            task_id="001_create_user",
            section="participants",
            item_id=0,
        )
        == first
    )

    assert (
        repository.get(
            task_id="001_create_user",
            section="participants",
            item_id=1,
        )
        == second
    )


def test_sections_are_stored_in_separate_directories(repository):
    task = repository.save(
        task_id="001_create_user",
        section="task",
        item_id=0,
        content="Task description",
        history=[],
    )
    sequence = repository.save(
        task_id="001_create_user",
        section="sequence",
        item_id=0,
        content="Task sequence",
        history=[],
    )

    assert (
        repository.get(
            task_id="001_create_user",
            section="task",
            item_id=0,
        )
        == task
    )

    assert (
        repository.get(
            task_id="001_create_user",
            section="sequence",
            item_id=0,
        )
        == sequence
    )


def test_tasks_are_stored_in_separate_directories(repository):
    first = repository.save(
        task_id="001_create_user",
        section="task",
        item_id=0,
        content="First task",
        history=[],
    )
    second = repository.save(
        task_id="002_update_user",
        section="task",
        item_id=0,
        content="Second task",
        history=[],
    )

    assert (
        repository.get(
            task_id="001_create_user",
            section="task",
            item_id=0,
        )
        == first
    )

    assert (
        repository.get(
            task_id="002_update_user",
            section="task",
            item_id=0,
        )
        == second
    )


def test_save_preserves_unicode_content(repository):
    content = "Создать пользователя с именем Сергей"

    result = repository.save(
        task_id="001_create_user",
        section="task",
        item_id=0,
        content=content,
        history=[],
    )

    assert result["content"] == content

    saved = repository.get(
        task_id="001_create_user",
        section="task",
        item_id=0,
    )

    assert saved["content"] == content


def test_clear_removes_all_task_sections(repository, tmp_path):
    task_id = "001_create_user"

    repository.save(
        task_id=task_id,
        section="task",
        item_id=0,
        content="Task description",
        history=[],
    )
    repository.save(
        task_id=task_id,
        section="participants",
        item_id=0,
        content="UserRepository",
        history=[],
    )
    repository.save(
        task_id=task_id,
        section="sequence",
        item_id=0,
        content="Task sequence",
        history=[],
    )

    repository.clear(task_id=task_id)

    task_path = tmp_path / "task_sections" / task_id

    assert not task_path.exists()
    assert (
        repository.get(
            task_id=task_id,
            section="task",
            item_id=0,
        )
        is None
    )
    assert (
        repository.get(
            task_id=task_id,
            section="participants",
            item_id=0,
        )
        is None
    )
    assert (
        repository.get(
            task_id=task_id,
            section="sequence",
            item_id=0,
        )
        is None
    )


def test_clear_does_not_remove_other_tasks(repository):
    repository.save(
        task_id="001_create_user",
        section="task",
        item_id=0,
        content="First task",
        history=[],
    )
    second = repository.save(
        task_id="002_update_user",
        section="task",
        item_id=0,
        content="Second task",
        history=[],
    )

    repository.clear(task_id="001_create_user")

    assert (
        repository.get(
            task_id="001_create_user",
            section="task",
            item_id=0,
        )
        is None
    )
    assert (
        repository.get(
            task_id="002_update_user",
            section="task",
            item_id=0,
        )
        == second
    )


def test_clear_does_not_fail_when_task_does_not_exist(repository, tmp_path):
    repository.clear(task_id="001_create_user")

    assert not (tmp_path / "task_sections" / "001_create_user").exists()


def test_clear_does_not_remove_task_sections_directory(repository, tmp_path):
    repository.save(
        task_id="001_create_user",
        section="task",
        item_id=0,
        content="Task description",
        history=[],
    )

    repository.clear(task_id="001_create_user")

    assert (tmp_path / "task_sections").is_dir()
