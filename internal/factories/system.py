from __future__ import annotations

from typing import Protocol

from internal.commands import SystemCheckCommand


class Context(Protocol): ...


class SystemCheckFactory:
    def create(
        self,
        ctx: Context,
    ) -> tuple[SystemCheckCommand, dict]:
        command = SystemCheckCommand()
        data = {}

        return command, data
