from __future__ import annotations

import asyncio
import json
from pathlib import Path

import pytest

from internal.repositories.workflow import WorkflowRepository


def test_list_returns_empty_when_directory_does_not_exist(
    tmp_path: Path,
) -> None:
    repository = WorkflowRepository(tmp_path)

    assert asyncio.run(repository.list()) == []


def test_save_creates_workflows_directory(tmp_path: Path) -> None:
    repository = WorkflowRepository(tmp_path)

    asyncio.run(repository.save("workflow-1", {"name": "Checkout"}))

    assert repository.path.is_dir()


def test_save_creates_json_file(tmp_path: Path) -> None:
    repository = WorkflowRepository(tmp_path)
    data = {"id": "workflow-1", "name": "Checkout"}

    asyncio.run(repository.save("workflow-1", data))

    workflow_file = tmp_path / "workflows" / "workflow-1.json"

    assert workflow_file.is_file()
    assert json.loads(workflow_file.read_text(encoding="utf-8")) == data


def test_save_preserves_unicode(tmp_path: Path) -> None:
    repository = WorkflowRepository(tmp_path)
    data = {
        "name": "Обработка заказов",
        "description": "Рабочий процесс оформления заказа",
    }

    asyncio.run(repository.save("workflow-1", data))

    content = (tmp_path / "workflows" / "workflow-1.json").read_text(
        encoding="utf-8",
    )

    assert "Обработка заказов" in content
    assert "Рабочий процесс оформления заказа" in content
    assert json.loads(content) == data


def test_save_formats_json_with_indentation(tmp_path: Path) -> None:
    repository = WorkflowRepository(tmp_path)
    data = {
        "id": "workflow-1",
        "name": "Checkout",
        "tasks": ["research", "implement", "test"],
    }

    asyncio.run(repository.save("workflow-1", data))

    content = (tmp_path / "workflows" / "workflow-1.json").read_text(
        encoding="utf-8",
    )

    assert content == json.dumps(
        data,
        ensure_ascii=False,
        indent=4,
    )


def test_save_overwrites_existing_workflow(tmp_path: Path) -> None:
    repository = WorkflowRepository(tmp_path)

    asyncio.run(repository.save("workflow-1", {"status": "PENDING"}))
    asyncio.run(repository.save("workflow-1", {"status": "COMPLETED"}))

    assert asyncio.run(repository.get("workflow-1")) == {
        "status": "COMPLETED",
    }


def test_get_returns_saved_workflow(tmp_path: Path) -> None:
    repository = WorkflowRepository(tmp_path)
    data = {
        "id": "workflow-1",
        "name": "Checkout",
        "tasks": [
            {"id": "research", "depends_on": []},
            {"id": "implement", "depends_on": ["research"]},
        ],
    }

    asyncio.run(repository.save("workflow-1", data))

    assert asyncio.run(repository.get("workflow-1")) == data


def test_list_returns_all_workflows(tmp_path: Path) -> None:
    repository = WorkflowRepository(tmp_path)
    workflows = {
        "workflow-1": {"id": "workflow-1", "name": "First"},
        "workflow-2": {"id": "workflow-2", "name": "Second"},
        "workflow-3": {"id": "workflow-3", "name": "Third"},
    }

    for workflow_id, data in workflows.items():
        asyncio.run(repository.save(workflow_id, data))

    assert asyncio.run(repository.list()) == list(workflows.values())


def test_list_returns_workflows_in_sorted_filename_order(
    tmp_path: Path,
) -> None:
    repository = WorkflowRepository(tmp_path)

    asyncio.run(repository.save("workflow-3", {"id": "workflow-3"}))
    asyncio.run(repository.save("workflow-1", {"id": "workflow-1"}))
    asyncio.run(repository.save("workflow-2", {"id": "workflow-2"}))

    assert asyncio.run(repository.list()) == [
        {"id": "workflow-1"},
        {"id": "workflow-2"},
        {"id": "workflow-3"},
    ]


def test_list_ignores_non_json_files(tmp_path: Path) -> None:
    repository = WorkflowRepository(tmp_path)

    asyncio.run(repository.save("workflow-1", {"id": "workflow-1"}))

    (repository.path / "README.md").write_text(
        "Not a workflow.",
        encoding="utf-8",
    )
    (repository.path / "workflow-2.txt").write_text(
        "Not JSON.",
        encoding="utf-8",
    )

    assert asyncio.run(repository.list()) == [
        {"id": "workflow-1"},
    ]


def test_get_raises_when_workflow_does_not_exist(
    tmp_path: Path,
) -> None:
    repository = WorkflowRepository(tmp_path)

    with pytest.raises(FileNotFoundError):
        asyncio.run(repository.get("missing"))


def test_get_raises_for_invalid_json(tmp_path: Path) -> None:
    repository = WorkflowRepository(tmp_path)
    repository.path.mkdir(parents=True)

    (repository.path / "workflow-1.json").write_text(
        '{"name": invalid}',
        encoding="utf-8",
    )

    with pytest.raises(json.JSONDecodeError):
        asyncio.run(repository.get("workflow-1"))


def test_list_raises_when_workflow_contains_invalid_json(
    tmp_path: Path,
) -> None:
    repository = WorkflowRepository(tmp_path)
    repository.path.mkdir(parents=True)

    (repository.path / "workflow-1.json").write_text(
        '{"name": invalid}',
        encoding="utf-8",
    )

    with pytest.raises(json.JSONDecodeError):
        asyncio.run(repository.list())
