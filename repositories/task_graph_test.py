from __future__ import annotations

import asyncio
from pathlib import Path

import pytest

from repositories.task_graph import TaskGraphRepository


def test_init_sets_root(tmp_path: Path) -> None:
    repository = TaskGraphRepository(tmp_path)

    assert repository.root == tmp_path / "data" / "pipelines"


def test_list_creates_pipelines_directory(tmp_path: Path) -> None:
    repository = TaskGraphRepository(tmp_path)

    assert asyncio.run(repository.list()) == []
    assert repository.root.is_dir()


def test_list_returns_workflows(tmp_path: Path) -> None:
    pipelines = tmp_path / "data" / "pipelines"
    pipelines.mkdir(parents=True)

    (pipelines / "workflow-1.md").write_text(
        "# Workflow 1\n\nFirst workflow.",
        encoding="utf-8",
    )
    (pipelines / "workflow-2.md").write_text(
        "# Workflow 2\n\nSecond workflow.",
        encoding="utf-8",
    )

    repository = TaskGraphRepository(tmp_path)

    assert asyncio.run(repository.list()) == [
        {
            "id": "workflow-1",
            "markdown": "# Workflow 1\n\nFirst workflow.",
        },
        {
            "id": "workflow-2",
            "markdown": "# Workflow 2\n\nSecond workflow.",
        },
    ]


def test_list_returns_workflows_in_sorted_order(
    tmp_path: Path,
) -> None:
    pipelines = tmp_path / "data" / "pipelines"
    pipelines.mkdir(parents=True)

    for workflow_id in ["workflow-3", "workflow-1", "workflow-2"]:
        (pipelines / f"{workflow_id}.md").write_text(
            f"# {workflow_id}",
            encoding="utf-8",
        )

    repository = TaskGraphRepository(tmp_path)

    assert [workflow["id"] for workflow in asyncio.run(repository.list())] == [
        "workflow-1",
        "workflow-2",
        "workflow-3",
    ]


def test_list_ignores_non_markdown_files(tmp_path: Path) -> None:
    pipelines = tmp_path / "data" / "pipelines"
    pipelines.mkdir(parents=True)

    (pipelines / "workflow-1.md").write_text(
        "# Workflow 1",
        encoding="utf-8",
    )
    (pipelines / "workflow-2.json").write_text(
        '{"name": "Workflow 2"}',
        encoding="utf-8",
    )
    (pipelines / "README.txt").write_text(
        "Workflows",
        encoding="utf-8",
    )

    repository = TaskGraphRepository(tmp_path)

    assert asyncio.run(repository.list()) == [
        {
            "id": "workflow-1",
            "markdown": "# Workflow 1",
        },
    ]


def test_list_returns_empty_markdown(tmp_path: Path) -> None:
    pipelines = tmp_path / "data" / "pipelines"
    pipelines.mkdir(parents=True)
    (pipelines / "empty.md").write_text("", encoding="utf-8")

    repository = TaskGraphRepository(tmp_path)

    assert asyncio.run(repository.list()) == [
        {
            "id": "empty",
            "markdown": "",
        },
    ]


def test_list_reads_utf8_markdown(tmp_path: Path) -> None:
    pipelines = tmp_path / "data" / "pipelines"
    pipelines.mkdir(parents=True)
    content = "# Рабочий процесс\n\nОписание на русском языке."
    (pipelines / "workflow.md").write_text(
        content,
        encoding="utf-8",
    )

    repository = TaskGraphRepository(tmp_path)

    assert asyncio.run(repository.list()) == [
        {
            "id": "workflow",
            "markdown": content,
        },
    ]


def test_get_returns_workflow(tmp_path: Path) -> None:
    pipelines = tmp_path / "data" / "pipelines"
    pipelines.mkdir(parents=True)
    content = "# Deployment\n\nDeploy the application."
    (pipelines / "deployment.md").write_text(
        content,
        encoding="utf-8",
    )

    repository = TaskGraphRepository(tmp_path)

    assert asyncio.run(repository.get("deployment")) == {
        "id": "deployment",
        "markdown": content,
    }


def test_get_returns_utf8_markdown(tmp_path: Path) -> None:
    pipelines = tmp_path / "data" / "pipelines"
    pipelines.mkdir(parents=True)
    content = "# Развертывание\n\nРазвернуть приложение."
    (pipelines / "deployment.md").write_text(
        content,
        encoding="utf-8",
    )

    repository = TaskGraphRepository(tmp_path)

    assert asyncio.run(repository.get("deployment")) == {
        "id": "deployment",
        "markdown": content,
    }


def test_get_returns_empty_markdown(tmp_path: Path) -> None:
    pipelines = tmp_path / "data" / "pipelines"
    pipelines.mkdir(parents=True)
    (pipelines / "empty.md").write_text("", encoding="utf-8")

    repository = TaskGraphRepository(tmp_path)

    assert asyncio.run(repository.get("empty")) == {
        "id": "empty",
        "markdown": "",
    }


def test_get_raises_value_error_when_workflow_does_not_exist(
    tmp_path: Path,
) -> None:
    repository = TaskGraphRepository(tmp_path)

    with pytest.raises(
        ValueError,
        match="Workflow not found: missing",
    ):
        asyncio.run(repository.get("missing"))


def test_save_creates_pipelines_directory(tmp_path: Path) -> None:
    repository = TaskGraphRepository(tmp_path)

    asyncio.run(repository.save("workflow-1", "# Workflow 1"))

    assert repository.root.is_dir()
    assert (repository.root / "workflow-1.md").read_text(
        encoding="utf-8",
    ) == "# Workflow 1"


def test_save_writes_markdown(tmp_path: Path) -> None:
    repository = TaskGraphRepository(tmp_path)
    content = "# Deployment\n\nDeploy the application."

    asyncio.run(repository.save("deployment", content))

    assert (repository.root / "deployment.md").read_text(
        encoding="utf-8",
    ) == content


def test_save_writes_utf8_markdown(tmp_path: Path) -> None:
    repository = TaskGraphRepository(tmp_path)
    content = "# Развертывание\n\nРазвернуть приложение."

    asyncio.run(repository.save("deployment", content))

    assert (repository.root / "deployment.md").read_text(
        encoding="utf-8",
    ) == content


def test_save_writes_empty_markdown(tmp_path: Path) -> None:
    repository = TaskGraphRepository(tmp_path)

    asyncio.run(repository.save("empty", ""))

    assert (repository.root / "empty.md").read_text(
        encoding="utf-8",
    ) == ""


def test_save_replaces_existing_workflow(tmp_path: Path) -> None:
    repository = TaskGraphRepository(tmp_path)

    asyncio.run(repository.save("workflow-1", "# Original"))
    asyncio.run(repository.save("workflow-1", "# Updated"))

    assert (repository.root / "workflow-1.md").read_text(
        encoding="utf-8",
    ) == "# Updated"


def test_save_does_not_change_other_workflows(
    tmp_path: Path,
) -> None:
    repository = TaskGraphRepository(tmp_path)

    asyncio.run(repository.save("workflow-1", "# Workflow 1"))
    asyncio.run(repository.save("workflow-2", "# Workflow 2"))
    asyncio.run(repository.save("workflow-1", "# Updated Workflow 1"))

    assert (repository.root / "workflow-1.md").read_text(
        encoding="utf-8",
    ) == "# Updated Workflow 1"
    assert (repository.root / "workflow-2.md").read_text(
        encoding="utf-8",
    ) == "# Workflow 2"


def test_save_replaces_existing_temporary_file(
    tmp_path: Path,
) -> None:
    repository = TaskGraphRepository(tmp_path)
    repository.root.mkdir(parents=True)

    temporary_path = repository.root / "workflow-1.tmp"
    temporary_path.write_text(
        "Old temporary content",
        encoding="utf-8",
    )

    asyncio.run(repository.save("workflow-1", "# New workflow"))

    assert (repository.root / "workflow-1.md").read_text(
        encoding="utf-8",
    ) == "# New workflow"
    assert not temporary_path.exists()


def test_get_returns_saved_workflow(tmp_path: Path) -> None:
    repository = TaskGraphRepository(tmp_path)
    content = "# Workflow\n\nSaved workflow."

    asyncio.run(repository.save("workflow-1", content))

    assert asyncio.run(repository.get("workflow-1")) == {
        "id": "workflow-1",
        "markdown": content,
    }


def test_list_returns_saved_workflows(tmp_path: Path) -> None:
    repository = TaskGraphRepository(tmp_path)

    asyncio.run(repository.save("workflow-2", "# Workflow 2"))
    asyncio.run(repository.save("workflow-1", "# Workflow 1"))

    assert asyncio.run(repository.list()) == [
        {
            "id": "workflow-1",
            "markdown": "# Workflow 1",
        },
        {
            "id": "workflow-2",
            "markdown": "# Workflow 2",
        },
    ]
