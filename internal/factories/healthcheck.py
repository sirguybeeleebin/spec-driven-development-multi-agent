from __future__ import annotations

import asyncio

from internal.commands import HealthcheckCommand


class HealthcheckFactory:
    def create(
        self,
        request: dict,
        queue: asyncio.Queue,
    ) -> tuple[HealthcheckCommand, dict]:
        return HealthcheckCommand(), request["args"]
