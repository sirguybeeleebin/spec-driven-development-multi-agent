import asyncio

from internal.commands.healthcheck import HealthcheckCommand


def test_execute_returns_ok_status():
    command = HealthcheckCommand()

    result = asyncio.run(command.execute({}))

    assert result == {"status": "ok"}


def test_execute_returns_dict():
    command = HealthcheckCommand()

    result = asyncio.run(command.execute({}))

    assert isinstance(result, dict)


def test_execute_does_not_modify_args():
    command = HealthcheckCommand()
    args = {"root": "/tmp/project", "request_id": "123"}

    asyncio.run(command.execute(args))

    assert args == {
        "root": "/tmp/project",
        "request_id": "123",
    }


def test_execute_accepts_empty_args():
    command = HealthcheckCommand()

    result = asyncio.run(command.execute({}))

    assert result == {"status": "ok"}


def test_execute_accepts_additional_args():
    command = HealthcheckCommand()

    result = asyncio.run(
        command.execute(
            {
                "root": "/tmp/project",
                "extra": "value",
            }
        )
    )

    assert result == {"status": "ok"}
