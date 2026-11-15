from __future__ import annotations


class SystemCheckCommand:
    async def execute(self, data: dict) -> dict:
        return {"status": "ok"}
