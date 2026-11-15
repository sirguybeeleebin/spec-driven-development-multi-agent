from __future__ import annotations

import asyncio
import json
from pathlib import Path

import pytest

from internal.repositories.execution import ExecutionRepository


def test_list_returns_empty_when_directory_does_not_exist(
    tmp_path: Path,
) -> None:
    repository = ExecutionRepository(tmp_path)

    assert asyncio.run(repository.list()) == []


def test_get_returns_saved_execution(tmp_path: Path) -> None:
    repository = ExecutionRepository(tmp_path)
    data = {
        "status": "SUCCESS",
        "task_id": "checkout",
        "results": [],
    }

    asyncio.run(repository.save("execution-1", data))

    assert asyncio.run(repository.get("execution-1")) == data


def test_save_creates_executions_directory(tmp_path: Path) -> None:
    repository = ExecutionRepository(tmp_path)

    asyncio.run(repository.save("execution-1", {"status": "SUCCESS"}))

    assert (tmp_path / "executions").is_dir()


def test_save_creates_json_file(tmp_path: Path) -> None:
    repository = ExecutionRepository(tmp_path)
    data = {"status": "SUCCESS"}

    asyncio.run(repository.save("execution-1", data))

    path = tmp_path / "executions" / "execution-1.json"

    assert path.is_file()
    assert json.loads(path.read_text(encoding="utf-8")) == data


def test_save_preserves_unicode(tmp_path: Path) -> None:
    repository = ExecutionRepository(tmp_path)
    data = {"summary": "Выполнение завершено"}

    asyncio.run(repository.save("execution-1", data))

    content = (tmp_path / "executions" / "execution-1.json").read_text(encoding="utf-8")

    assert "Выполнение завершено" in content
    assert asyncio.run(repository.get("execution-1")) == data


def test_save_formats_json_with_indentation(tmp_path: Path) -> None:
    repository = ExecutionRepository(tmp_path)

    asyncio.run(
        repository.save(
            "execution-1",
            {"status": "SUCCESS", "results": []},
        )
    )

    content = (tmp_path / "executions" / "execution-1.json").read_text(encoding="utf-8")

    assert content == json.dumps(
        {"status": "SUCCESS", "results": []},
        ensure_ascii=False,
        indent=4,
    )


def test_save_overwrites_existing_execution(tmp_path: Path) -> None:
    repository = ExecutionRepository(tmp_path)

    asyncio.run(repository.save("execution-1", {"status": "RUNNING"}))
    asyncio.run(repository.save("execution-1", {"status": "SUCCESS"}))

    assert asyncio.run(repository.get("execution-1")) == {
        "status": "SUCCESS",
    }


def test_list_returns_all_executions(tmp_path: Path) -> None:
    repository = ExecutionRepository(tmp_path)

    asyncio.run(repository.save("execution-1", {"id": "execution-1"}))
    asyncio.run(repository.save("execution-2", {"id": "execution-2"}))

    result = asyncio.run(repository.list())

    assert result == [
        {"id": "execution-1"},
        {"id": "execution-2"},
    ]


def test_list_returns_executions_in_sorted_filename_order(
    tmp_path: Path,
) -> None:
    repository = ExecutionRepository(tmp_path)

    asyncio.run(repository.save("execution-3", {"id": "execution-3"}))
    asyncio.run(repository.save("execution-1", {"id": "execution-1"}))
    asyncio.run(repository.save("execution-2", {"id": "execution-2"}))

    result = asyncio.run(repository.list())

    assert result == [
        {"id": "execution-1"},
        {"id": "execution-2"},
        {"id": "execution-3"},
    ]


def test_list_ignores_non_json_files(tmp_path: Path) -> None:
    repository = ExecutionRepository(tmp_path)
    executions_path = tmp_path / "executions"
    executions_path.mkdir()

    (executions_path / "notes.txt").write_text(
        "Not an execution",
        encoding="utf-8",
    )
    (executions_path / "execution-1.json").write_text(
        '{"id": "execution-1"}',
        encoding="utf-8",
    )

    assert asyncio.run(repository.list()) == [
        {"id": "execution-1"},
    ]


def test_get_raises_when_execution_does_not_exist(
    tmp_path: Path,
) -> None:
    repository = ExecutionRepository(tmp_path)

    with pytest.raises(FileNotFoundError):
        asyncio.run(repository.get("missing"))


def test_get_raises_for_invalid_json(tmp_path: Path) -> None:
    repository = ExecutionRepository(tmp_path)
    executions_path = tmp_path / "executions"
    executions_path.mkdir()

    (executions_path / "execution-1.json").write_text(
        "{invalid json}",
        encoding="utf-8",
    )

    with pytest.raises(json.JSONDecodeError):
        asyncio.run(repository.get("execution-1"))


def test_list_raises_when_execution_contains_invalid_json(
    tmp_path: Path,
) -> None:
    repository = ExecutionRepository(tmp_path)
    executions_path = tmp_path / "executions"
    executions_path.mkdir()

    (executions_path / "execution-1.json").write_text(
        "{invalid json}",
        encoding="utf-8",
    )

    with pytest.raises(json.JSONDecodeError):
        asyncio.run(repository.list())
