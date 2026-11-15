from __future__ import annotations

import asyncio
from pathlib import Path

import pytest

from context.context import Context
from models import (
    ExecutionActions,
    SystemActions,
    SystemDesignActions,
    TaskActions,
    TaskGraphActions,
)
from models.ipc import Actors


@pytest.fixture
def context() -> Context:
    return Context(
        actor=Actors.SYSTEM,
        action=SystemActions.CHECK,
        root=Path("/tmp/project"),
        args={"key": "value"},
        queue=asyncio.Queue(),
    )


def test_init(context: Context) -> None:
    assert context.actor == Actors.SYSTEM
    assert context.action == SystemActions.CHECK
    assert context.root == Path("/tmp/project")
    assert context.args == {"key": "value"}
    assert isinstance(context.queue, asyncio.Queue)


def test_actor_setter(context: Context) -> None:
    context.actor = Actors.TASK

    assert context.actor == Actors.TASK


def test_action_setter(context: Context) -> None:
    context.action = TaskActions.RUN

    assert context.action == TaskActions.RUN


def test_root_setter(context: Context) -> None:
    root = Path("/tmp/updated-project")

    context.root = root

    assert context.root == root


def test_args_setter(context: Context) -> None:
    args = {"task_id": "task-1"}

    context.args = args

    assert context.args is args
    assert context.args == {"task_id": "task-1"}


def test_queue_setter(context: Context) -> None:
    queue = asyncio.Queue()

    context.queue = queue

    assert context.queue is queue


@pytest.mark.parametrize(
    "action",
    [
        SystemActions.CHECK,
        TaskActions.RUN,
        TaskGraphActions.RUN,
        ExecutionActions.LIST,
        SystemDesignActions.GET_STATE,
    ],
)
def test_action_accepts_all_action_types(action) -> None:
    context = Context(
        actor=Actors.SYSTEM,
        action=action,
        root=Path("/tmp/project"),
        args={},
        queue=asyncio.Queue(),
    )

    assert context.action == action


def test_args_preserves_mutability(context: Context) -> None:
    context.args["another_key"] = "another_value"

    assert context.args == {
        "key": "value",
        "another_key": "another_value",
    }


def test_queue_preserves_items(context: Context) -> None:
    item = {"type": "event"}

    context.queue.put_nowait(item)

    assert context.queue.get_nowait() is item
