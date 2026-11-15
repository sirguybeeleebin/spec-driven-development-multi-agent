from __future__ import annotations

import pytest

from internal.commands.system import SystemCheckCommand


@pytest.mark.asyncio
async def test_system_check_returns_ok() -> None:
    command = SystemCheckCommand()

    result = await command.execute({})

    assert result == {"status": "ok"}


@pytest.mark.asyncio
async def test_system_check_ignores_input_data() -> None:
    command = SystemCheckCommand()

    result = await command.execute(
        {
            "request_id": "request-1",
            "actor": "cli",
            "action": "system.check",
            "root": "/tmp/project",
            "args": {"unexpected": "value"},
        }
    )

    assert result == {"status": "ok"}


@pytest.mark.asyncio
async def test_system_check_returns_dict() -> None:
    command = SystemCheckCommand()

    result = await command.execute({})

    assert isinstance(result, dict)
