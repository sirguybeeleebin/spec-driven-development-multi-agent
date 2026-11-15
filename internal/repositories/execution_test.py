from __future__ import annotations

import asyncio
import json
from pathlib import Path

import pytest

from internal.repositories.execution import ExecutionRepository


def test_init_creates_executions_directory(tmp_path: Path) -> None:
    repository = ExecutionRepository(root=tmp_path)

    assert repository.root == tmp_path
    assert (tmp_path / "data" / "executions").is_dir()


def test_create_saves_execution(tmp_path: Path) -> None:
    async def scenario() -> None:
        repository = ExecutionRepository(root=tmp_path)
        execution = {
            "id": "execution-1",
            "actor": "task",
            "status": "running",
            "description": "Тестовое выполнение",
        }

        await repository.create(execution)

        path = tmp_path / "data" / "executions" / "execution-1.json"

        assert path.is_file()
        assert json.loads(path.read_text(encoding="utf-8")) == execution

    asyncio.run(scenario())


def test_create_raises_error_when_execution_already_exists(
    tmp_path: Path,
) -> None:
    async def scenario() -> None:
        repository = ExecutionRepository(root=tmp_path)
        execution = {
            "id": "execution-1",
            "status": "running",
        }

        await repository.create(execution)

        with pytest.raises(
            ValueError,
            match="Execution already exists: execution-1",
        ):
            await repository.create(execution)

    asyncio.run(scenario())


def test_get_returns_execution(tmp_path: Path) -> None:
    async def scenario() -> None:
        repository = ExecutionRepository(root=tmp_path)
        execution = {
            "id": "execution-1",
            "actor": "task",
            "status": "running",
        }

        await repository.create(execution)

        result = await repository.get("execution-1")

        assert result == execution

    asyncio.run(scenario())


def test_get_returns_none_when_execution_does_not_exist(
    tmp_path: Path,
) -> None:
    async def scenario() -> None:
        repository = ExecutionRepository(root=tmp_path)

        result = await repository.get("missing")

        assert result is None

    asyncio.run(scenario())


def test_list_returns_executions_sorted_by_id(tmp_path: Path) -> None:
    async def scenario() -> None:
        repository = ExecutionRepository(root=tmp_path)
        executions = [
            {"id": "execution-3", "status": "completed"},
            {"id": "execution-1", "status": "running"},
            {"id": "execution-2", "status": "failed"},
        ]

        for execution in executions:
            await repository.create(execution)

        result = await repository.list()

        assert result == [
            {"id": "execution-1", "status": "running"},
            {"id": "execution-2", "status": "failed"},
            {"id": "execution-3", "status": "completed"},
        ]

    asyncio.run(scenario())


def test_list_returns_empty_list_when_no_executions_exist(
    tmp_path: Path,
) -> None:
    async def scenario() -> None:
        repository = ExecutionRepository(root=tmp_path)

        result = await repository.list()

        assert result == []

    asyncio.run(scenario())


def test_save_creates_execution_when_it_does_not_exist(
    tmp_path: Path,
) -> None:
    async def scenario() -> None:
        repository = ExecutionRepository(root=tmp_path)
        execution = {
            "id": "execution-1",
            "actor": "workflow",
            "status": "running",
        }

        await repository.save(execution)

        assert await repository.get("execution-1") == execution

    asyncio.run(scenario())


def test_save_updates_existing_execution(tmp_path: Path) -> None:
    async def scenario() -> None:
        repository = ExecutionRepository(root=tmp_path)
        execution = {
            "id": "execution-1",
            "actor": "task",
            "status": "running",
        }
        updated_execution = {
            "id": "execution-1",
            "actor": "task",
            "status": "completed",
            "result": "success",
        }

        await repository.create(execution)
        await repository.save(updated_execution)

        assert await repository.get("execution-1") == updated_execution

    asyncio.run(scenario())
