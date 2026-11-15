import asyncio
from pathlib import Path

from internal.context.context import Context
from internal.models import Actors, SystemActions


def test_init(tmp_path: Path) -> None:
    actor = Actors.SYSTEM
    action = SystemActions.CHECK
    args = {"key": "value"}
    queue = asyncio.Queue()

    context = Context(
        actor=actor,
        action=action,
        root=tmp_path,
        args=args,
        queue=queue,
    )

    assert context.actor == actor
    assert context.action == action
    assert context.root == tmp_path
    assert context.args == args
    assert context.queue is queue


def test_set_actor(tmp_path: Path) -> None:
    context = Context(
        actor=Actors.SYSTEM,
        action=SystemActions.CHECK,
        root=tmp_path,
        args={},
        queue=asyncio.Queue(),
    )

    context.actor = Actors.TASK

    assert context.actor == Actors.TASK


def test_set_action(tmp_path: Path) -> None:
    context = Context(
        actor=Actors.SYSTEM,
        action=SystemActions.CHECK,
        root=tmp_path,
        args={},
        queue=asyncio.Queue(),
    )

    context.action = SystemActions.CHECK

    assert context.action == SystemActions.CHECK


def test_set_root(tmp_path: Path) -> None:
    context = Context(
        actor=Actors.SYSTEM,
        action=SystemActions.CHECK,
        root=tmp_path,
        args={},
        queue=asyncio.Queue(),
    )
    new_root = tmp_path / "project"

    context.root = new_root

    assert context.root == new_root


def test_set_args(tmp_path: Path) -> None:
    context = Context(
        actor=Actors.SYSTEM,
        action=SystemActions.CHECK,
        root=tmp_path,
        args={},
        queue=asyncio.Queue(),
    )
    args = {"key": "value"}

    context.args = args

    assert context.args is args


def test_set_queue(tmp_path: Path) -> None:
    context = Context(
        actor=Actors.SYSTEM,
        action=SystemActions.CHECK,
        root=tmp_path,
        args={},
        queue=asyncio.Queue(),
    )
    queue = asyncio.Queue()

    context.queue = queue

    assert context.queue is queue
