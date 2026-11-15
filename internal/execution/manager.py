from __future__ import annotations

import asyncio


class ExecutionManager:
    def __init__(self) -> None:
        self._tasks: dict[str, asyncio.Task] = {}

    def register(
        self,
        execution_id: str,
        task: asyncio.Task,
    ) -> None:
        self._tasks[execution_id] = task

    def cancel(self, execution_id: str) -> None:
        task = self._tasks.get(execution_id)

        if task is not None and not task.done():
            task.cancel()

    def list(self) -> list[dict]:
        return [
            {
                "id": execution_id,
                "status": (
                    "cancelled"
                    if task.cancelled()
                    else "completed"
                    if task.done() and task.exception() is None
                    else "error"
                    if task.done()
                    else "running"
                ),
            }
            for execution_id, task in self._tasks.items()
        ]

    def remove(self, execution_id: str) -> None:
        self._tasks.pop(execution_id, None)
