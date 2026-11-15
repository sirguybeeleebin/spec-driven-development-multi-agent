import json
from typing import Protocol

from internal.models import Role


class LLMClient(Protocol):
    def complete(
        self,
        messages: list[dict],
        tools: list[dict] | None = None,
    ) -> tuple[dict, dict]: ...


class Tool(Protocol):
    @property
    def name(self) -> str: ...

    def get_openai_schema(self) -> dict: ...

    def execute(self, args: dict) -> dict: ...


class Guardrail(Protocol):
    def check(self, *, tool_call: dict) -> None: ...


class PromptProvider(Protocol):
    @property
    def system(self) -> str: ...

    @property
    def final_user(self) -> str: ...

    def format_user(
        self,
        *,
        root: str,
        goal: str,
        current_fqn: str,
        current_interface: dict,
        related_interfaces: list[dict],
        sequence: dict,
        constitution: str,
        researcher_agent_results: dict,
        skills: list[dict],
    ) -> str: ...

    def parse_final_response(self, response: str) -> dict: ...


class ImplementerAgent:
    def __init__(
        self,
        *,
        llm: LLMClient,
        tools: list[Tool],
        guardrails: list[Guardrail],
        prompt_provider: PromptProvider,
        num_iterations: int,
    ) -> None:
        self._llm = llm
        self._tools = tools
        self._guardrails = guardrails
        self._prompt_provider = prompt_provider
        self._num_iterations = num_iterations

    def run(
        self,
        *,
        root: str,
        goal: str,
        current_fqn: str,
        current_interface: dict,
        related_interfaces: list[dict],
        sequence: dict,
        constitution: str,
        researcher_agent_results: dict,
        skills: list[dict],
    ) -> dict:
        messages = [
            {
                "role": Role.SYSTEM,
                "content": self._prompt_provider.system,
            },
            {
                "role": Role.USER,
                "content": self._prompt_provider.format_user(
                    root=root,
                    goal=goal,
                    current_fqn=current_fqn,
                    current_interface=current_interface,
                    related_interfaces=related_interfaces,
                    sequence=sequence,
                    constitution=constitution,
                    researcher_agent_results=researcher_agent_results,
                    skills=skills,
                ),
            },
        ]

        metrics = []

        for _ in range(self._num_iterations):
            response, iteration_metrics = self._llm.complete(
                messages=messages,
                tools=[tool.get_openai_schema() for tool in self._tools],
            )
            messages.append(response)
            metrics.append(iteration_metrics)

            for tool_call in response.get("tool_calls", []):
                for guardrail in self._guardrails:
                    guardrail.check(tool_call=tool_call)

                name = tool_call["function"]["name"]
                args = json.loads(tool_call["function"]["arguments"])
                tool = next(tool for tool in self._tools if tool.name == name)

                try:
                    result = tool.execute(args)
                except Exception as error:
                    result = {"error": str(error)}

                messages.append(
                    {
                        "role": Role.TOOL,
                        "tool_call_id": tool_call["id"],
                        "content": json.dumps(result, ensure_ascii=False),
                    }
                )

            if not response.get("tool_calls"):
                break

        messages.append(
            {
                "role": Role.USER,
                "content": self._prompt_provider.final_user,
            }
        )

        response, final_metrics = self._llm.complete(
            messages=messages,
            tools=[tool.get_openai_schema() for tool in self._tools],
        )
        messages.append(response)
        metrics.append(final_metrics)

        final = self._prompt_provider.parse_final_response(
            response["content"],
        )

        return {
            "final": final,
            "messages": messages,
            "metrics": metrics,
        }
