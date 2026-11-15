import asyncio

import pytest

from internal.execution.manager import ExecutionManager


def test_register_and_list_running_task() -> None:
    async def run() -> None:
        manager = ExecutionManager()
        task = asyncio.create_task(asyncio.Event().wait())

        manager.register("execution-1", task)

        assert manager.list() == [
            {
                "id": "execution-1",
                "status": "running",
            }
        ]

        task.cancel()

        with pytest.raises(asyncio.CancelledError):
            await task

    asyncio.run(run())


def test_list_completed_task() -> None:
    async def run() -> None:
        manager = ExecutionManager()
        task = asyncio.create_task(asyncio.sleep(0))

        manager.register("execution-1", task)
        await task

        assert manager.list() == [
            {
                "id": "execution-1",
                "status": "completed",
            }
        ]

    asyncio.run(run())


def test_list_failed_task() -> None:
    async def run() -> None:
        manager = ExecutionManager()

        async def fail() -> None:
            raise RuntimeError("Execution failed")

        task = asyncio.create_task(fail())
        manager.register("execution-1", task)

        with pytest.raises(RuntimeError, match="Execution failed"):
            await task

        assert manager.list() == [
            {
                "id": "execution-1",
                "status": "error",
            }
        ]

    asyncio.run(run())


def test_list_cancelled_task() -> None:
    async def run() -> None:
        manager = ExecutionManager()
        task = asyncio.create_task(asyncio.Event().wait())

        manager.register("execution-1", task)
        task.cancel()

        with pytest.raises(asyncio.CancelledError):
            await task

        assert manager.list() == [
            {
                "id": "execution-1",
                "status": "cancelled",
            }
        ]

    asyncio.run(run())


def test_cancel_running_task() -> None:
    async def run() -> None:
        manager = ExecutionManager()
        task = asyncio.create_task(asyncio.Event().wait())

        manager.register("execution-1", task)
        manager.cancel("execution-1")

        with pytest.raises(asyncio.CancelledError):
            await task

        assert task.cancelled()

    asyncio.run(run())


def test_cancel_unknown_execution() -> None:
    manager = ExecutionManager()

    manager.cancel("unknown")

    assert manager.list() == []


def test_cancel_completed_task() -> None:
    async def run() -> None:
        manager = ExecutionManager()
        task = asyncio.create_task(asyncio.sleep(0))

        manager.register("execution-1", task)
        await task

        manager.cancel("execution-1")

        assert not task.cancelled()
        assert manager.list() == [
            {
                "id": "execution-1",
                "status": "completed",
            }
        ]

    asyncio.run(run())


def test_remove_execution() -> None:
    async def run() -> None:
        manager = ExecutionManager()
        task = asyncio.create_task(asyncio.Event().wait())

        manager.register("execution-1", task)
        manager.remove("execution-1")

        assert manager.list() == []

        task.cancel()

        with pytest.raises(asyncio.CancelledError):
            await task

    asyncio.run(run())


def test_remove_unknown_execution() -> None:
    manager = ExecutionManager()

    manager.remove("unknown")

    assert manager.list() == []
