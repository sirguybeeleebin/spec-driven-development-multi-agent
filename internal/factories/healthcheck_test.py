import asyncio

from internal.commands.healthcheck import HealthcheckCommand
from internal.factories.healthcheck import HealthcheckFactory


def test_create_returns_healthcheck_command():
    factory = HealthcheckFactory()

    command, _ = factory.create(
        {
            "args": {},
        },
        asyncio.Queue(),
    )

    assert isinstance(command, HealthcheckCommand)


def test_create_returns_request_args():
    factory = HealthcheckFactory()
    args = {
        "root": "/tmp/project",
        "request_id": "123",
    }

    _, command_args = factory.create(
        {
            "args": args,
        },
        asyncio.Queue(),
    )

    assert command_args is args


def test_create_preserves_empty_args():
    factory = HealthcheckFactory()
    args = {}

    _, command_args = factory.create(
        {
            "args": args,
        },
        asyncio.Queue(),
    )

    assert command_args == {}


def test_create_does_not_modify_request():
    factory = HealthcheckFactory()
    request = {
        "actor": "system",
        "action": "check",
        "args": {"root": "/tmp/project"},
    }

    factory.create(request, asyncio.Queue())

    assert request == {
        "actor": "system",
        "action": "check",
        "args": {"root": "/tmp/project"},
    }


def test_create_command_can_be_executed():
    factory = HealthcheckFactory()

    command, args = factory.create(
        {
            "args": {},
        },
        asyncio.Queue(),
    )

    result = asyncio.run(command.execute(args))

    assert result == {"status": "ok"}


def test_create_returns_independent_commands():
    factory = HealthcheckFactory()
    request = {"args": {}}

    first_command, _ = factory.create(request, asyncio.Queue())
    second_command, _ = factory.create(request, asyncio.Queue())

    assert first_command is not second_command
