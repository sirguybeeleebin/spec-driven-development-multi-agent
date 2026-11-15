from __future__ import annotations

import asyncio

import pytest

from execution.manager import ExecutionManager


@pytest.fixture
def manager() -> ExecutionManager:
    return ExecutionManager()


def test_register(manager: ExecutionManager) -> None:
    async def check() -> None:
        task = asyncio.create_task(asyncio.Event().wait())

        manager.register("execution-1", task)

        assert manager.list() == [
            {"id": "execution-1", "status": "running"},
        ]

        task.cancel()

    asyncio.run(check())


def test_register_replaces_existing_task(
    manager: ExecutionManager,
) -> None:
    async def check() -> None:
        first_task = asyncio.create_task(asyncio.Event().wait())
        second_task = asyncio.create_task(asyncio.Event().wait())

        manager.register("execution-1", first_task)
        manager.register("execution-1", second_task)

        assert manager.list() == [
            {"id": "execution-1", "status": "running"},
        ]

        first_task.cancel()
        second_task.cancel()

    asyncio.run(check())


def test_cancel(manager: ExecutionManager) -> None:
    async def check() -> None:
        task = asyncio.create_task(asyncio.Event().wait())
        manager.register("execution-1", task)

        manager.cancel("execution-1")

        assert task.cancelling() == 1

        with pytest.raises(asyncio.CancelledError):
            await task

    asyncio.run(check())


def test_cancel_unknown_execution(
    manager: ExecutionManager,
) -> None:
    manager.cancel("unknown")

    assert manager.list() == []


def test_cancel_completed_task(
    manager: ExecutionManager,
) -> None:
    async def check() -> None:
        async def run() -> None:
            return None

        task = asyncio.create_task(run())
        manager.register("execution-1", task)

        await task
        manager.cancel("execution-1")

        assert task.done()
        assert not task.cancelled()

    asyncio.run(check())


def test_list_empty(manager: ExecutionManager) -> None:
    assert manager.list() == []


def test_list_running(manager: ExecutionManager) -> None:
    async def check() -> None:
        task = asyncio.create_task(asyncio.Event().wait())
        manager.register("execution-1", task)

        assert manager.list() == [
            {"id": "execution-1", "status": "running"},
        ]

        task.cancel()

    asyncio.run(check())


def test_list_completed(manager: ExecutionManager) -> None:
    async def check() -> None:
        async def run() -> None:
            return None

        task = asyncio.create_task(run())
        manager.register("execution-1", task)

        await task

        assert manager.list() == [
            {"id": "execution-1", "status": "completed"},
        ]

    asyncio.run(check())


def test_list_cancelled(manager: ExecutionManager) -> None:
    async def check() -> None:
        task = asyncio.create_task(asyncio.Event().wait())
        manager.register("execution-1", task)

        task.cancel()

        with pytest.raises(asyncio.CancelledError):
            await task

        assert manager.list() == [
            {"id": "execution-1", "status": "cancelled"},
        ]

    asyncio.run(check())


def test_list_error(manager: ExecutionManager) -> None:
    async def check() -> None:
        async def run() -> None:
            raise RuntimeError("Execution failed")

        task = asyncio.create_task(run())
        manager.register("execution-1", task)

        with pytest.raises(RuntimeError, match="Execution failed"):
            await task

        assert manager.list() == [
            {"id": "execution-1", "status": "error"},
        ]

    asyncio.run(check())


def test_list_preserves_registration_order(
    manager: ExecutionManager,
) -> None:
    async def check() -> None:
        first_task = asyncio.create_task(asyncio.Event().wait())
        second_task = asyncio.create_task(asyncio.Event().wait())

        manager.register("execution-1", first_task)
        manager.register("execution-2", second_task)

        assert manager.list() == [
            {"id": "execution-1", "status": "running"},
            {"id": "execution-2", "status": "running"},
        ]

        first_task.cancel()
        second_task.cancel()

    asyncio.run(check())


def test_remove(manager: ExecutionManager) -> None:
    async def check() -> None:
        task = asyncio.create_task(asyncio.Event().wait())
        manager.register("execution-1", task)

        manager.remove("execution-1")

        assert manager.list() == []

        task.cancel()

    asyncio.run(check())


def test_remove_unknown_execution(
    manager: ExecutionManager,
) -> None:
    manager.remove("unknown")

    assert manager.list() == []


def test_remove_does_not_cancel_task(
    manager: ExecutionManager,
) -> None:
    async def check() -> None:
        task = asyncio.create_task(asyncio.Event().wait())
        manager.register("execution-1", task)

        manager.remove("execution-1")

        assert not task.done()

        task.cancel()

    asyncio.run(check())
