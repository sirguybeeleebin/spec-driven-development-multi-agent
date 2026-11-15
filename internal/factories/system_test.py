from __future__ import annotations

from internal.commands import SystemCheckCommand
from internal.factories.system import SystemCheckFactory


def test_system_check_factory_creates_command() -> None:
    command, data = SystemCheckFactory().create(None)

    assert isinstance(command, SystemCheckCommand)
    assert data == {}
