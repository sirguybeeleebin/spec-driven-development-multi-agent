from unittest.mock import Mock

from commands import SystemCheckCommand
from context import Context
from factories.system import make_system_check_command


def test_make_system_check_command_creates_command() -> None:
    ctx = Mock(spec=Context)
    ctx.args = {"root": "/tmp/project"}

    command, args = make_system_check_command(ctx)

    assert isinstance(command, SystemCheckCommand)
    assert args is ctx.args


def test_make_system_check_command_returns_context_args() -> None:
    args = {
        "check": "system",
        "verbose": True,
    }
    ctx = Mock(spec=Context)
    ctx.args = args

    _, result = make_system_check_command(ctx)

    assert result == args
    assert result is args
