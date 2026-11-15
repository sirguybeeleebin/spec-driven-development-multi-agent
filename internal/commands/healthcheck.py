class HealthcheckCommand:
    async def execute(self, args: dict) -> dict:
        return {"status": "ok"}
