from typing import Protocol

from internal.models import Tools


class SkillRepository(Protocol):
    def read(self, name: str) -> str: ...


class LoadSkillTool:
    def __init__(self, *, repository: SkillRepository) -> None:
        self._repository = repository

    @property
    def name(self) -> str:
        return Tools.LOAD_SKILL

    def get_openai_schema(self) -> dict:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": (
                    "Load the full content of a skill. "
                    "Choose the skill by matching its description in the "
                    "`# Skills` section of the system prompt to the current task. "
                    "Pass the exact skill name listed there. "
                    "Use this tool when you need the detailed instructions "
                    "or conventions provided by that skill."
                ),
                "strict": True,
                "parameters": {
                    "type": "object",
                    "properties": {
                        "name": {
                            "type": "string",
                            "description": (
                                "Exact name of the skill selected based on its "
                                "description in the `# Skills` section "
                                "of the system prompt."
                            ),
                        },
                    },
                    "required": ["name"],
                    "additionalProperties": False,
                },
            },
        }

    async def execute(self, args: dict[str, object]) -> dict[str, object]:
        name = args["name"]

        if not isinstance(name, str):
            raise TypeError("'name' must be a string")

        content = self._repository.read(name)

        return {
            "ok": True,
            "name": name,
            "content": content,
        }
