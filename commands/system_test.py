import pytest

from commands.system import SystemCheckCommand


@pytest.mark.asyncio
async def test_execute_returns_ok_status() -> None:
    command = SystemCheckCommand()

    result = await command.execute({})

    assert result == {"status": "ok"}


@pytest.mark.asyncio
async def test_execute_returns_dict() -> None:
    command = SystemCheckCommand()

    result = await command.execute({})

    assert isinstance(result, dict)
