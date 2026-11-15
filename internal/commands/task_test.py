from __future__ import annotations

from copy import deepcopy
from typing import Any

import pytest

from internal.commands.task import (
    TaskAddCommand,
    TaskRunCommand,
)
from internal.models import Agents, TestResultStatuses


class FakeAgent:
    def __init__(
        self,
        name: str,
        results: list[dict[str, Any]] | None = None,
        events: list[str] | None = None,
    ) -> None:
        self.name = name
        self.results = results or []
        self.calls: list[dict[str, Any]] = []
        self.events = events

    async def run(self, context: dict) -> dict:
        self.calls.append(deepcopy(context))

        if self.events is not None:
            self.events.append(self.name)

        return deepcopy(self.results.pop(0))


class FakeTaskRepository:
    def __init__(
        self,
        task: dict[str, Any] | None = None,
    ) -> None:
        self.task = deepcopy(task)
        self.added: list[tuple[str, str]] = []

    async def get(self, task_id: str) -> dict[str, Any]:
        return deepcopy(self.task)

    async def add(self, task_id: str, markdown: str) -> None:
        self.added.append((task_id, markdown))


class FakeSpecificationRepository:
    def __init__(self, specification: dict[str, Any]) -> None:
        self.specification = deepcopy(specification)
        self.requested_ids: list[str] = []

    async def get(self, specification_id: str) -> dict[str, Any]:
        self.requested_ids.append(specification_id)
        return deepcopy(self.specification)


class FakeConstitutionRepository:
    def __init__(self, constitution: str) -> None:
        self.constitution = constitution
        self.calls = 0

    async def get(self) -> str:
        self.calls += 1
        return self.constitution


class FakeTaskParser:
    def __init__(self, task: dict[str, Any]) -> None:
        self.task = deepcopy(task)
        self.parsed_texts: list[str] = []

    def parse(self, text: str) -> dict[str, Any]:
        self.parsed_texts.append(text)
        return deepcopy(self.task)


class FakeTaskMarkdownComposer:
    def __init__(self, markdown: str) -> None:
        self.markdown = markdown
        self.composed_tasks: list[dict[str, Any]] = []

    def compose(self, task: dict[str, Any]) -> str:
        self.composed_tasks.append(deepcopy(task))
        return self.markdown


@pytest.fixture
def task() -> dict[str, Any]:
    return {
        "goal": "Implement shopping cart",
        "participants": [
            {
                "fqn": "shop.cart.Cart",
                "role": "target",
                "interface": "class Cart: ...",
            },
            {
                "fqn": "shop.cart.Item",
                "role": "related",
                "interface": "class Item: ...",
            },
        ],
        "gherkins": [
            {
                "given": "An empty cart",
                "when": "An item is added",
                "then": "The cart contains the item",
            },
            {
                "given": "A cart with an item",
                "when": "The item is removed",
                "then": "The cart becomes empty",
            },
        ],
    }


@pytest.fixture
def task_markdown() -> str:
    return "# Shopping cart\n\nImplement a shopping cart."


@pytest.fixture
def task_repository(
    task_markdown: str,
) -> FakeTaskRepository:
    return FakeTaskRepository(
        {
            "task_id": "task-1",
            "markdown": task_markdown,
        }
    )


# ---------------------------------------------------------------------------
# TaskAddCommand
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_task_add(
    task_repository: FakeTaskRepository,
) -> None:
    specification = {
        "id": "specification-1",
        "sections": {},
    }
    specification_repository = FakeSpecificationRepository(specification)
    composer = FakeTaskMarkdownComposer("# Generated task")

    command = TaskAddCommand(
        specification_repository=specification_repository,
        task_repository=task_repository,
        task_markdown_composer=composer,
    )

    result = await command.execute(
        {
            "specification_id": "specification-1",
        }
    )

    assert result == {
        "task_id": "specification-1",
        "added": True,
    }

    assert specification_repository.requested_ids == ["specification-1"]
    assert composer.composed_tasks == [specification]
    assert task_repository.added == [
        ("specification-1", "# Generated task"),
    ]


@pytest.mark.asyncio
async def test_task_add_uses_specification_id_as_task_id(
    task_repository: FakeTaskRepository,
) -> None:
    specification_repository = FakeSpecificationRepository(
        {"id": "specification-42"},
    )
    composer = FakeTaskMarkdownComposer("# Task")

    command = TaskAddCommand(
        specification_repository=specification_repository,
        task_repository=task_repository,
        task_markdown_composer=composer,
    )

    result = await command.execute(
        {
            "specification_id": "specification-42",
        }
    )

    assert result["task_id"] == "specification-42"
    assert task_repository.added[0][0] == "specification-42"


# ---------------------------------------------------------------------------
# TaskRunCommand fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def agents() -> dict[str, FakeAgent]:
    return {
        "researcher": FakeAgent(
            "researcher",
            [
                {
                    "findings": ["Use a dictionary for cart items"],
                }
            ],
        ),
        "implementer": FakeAgent(
            "implementer",
            [
                {
                    "final": {
                        "files": ["cart.py"],
                    }
                },
                {
                    "final": {
                        "files": ["item.py"],
                    }
                },
            ],
        ),
        "tester": FakeAgent(
            "tester",
            [
                {
                    "final": {
                        "status": "PASSED",
                        "files": ["test_cart_add.py"],
                    }
                },
                {
                    "final": {
                        "status": TestResultStatuses.FAILED.value,
                        "files": ["test_cart_remove.py"],
                    }
                },
                {
                    "final": {
                        "status": "PASSED",
                        "files": ["test_item_add.py"],
                    }
                },
                {
                    "final": {
                        "status": "PASSED",
                        "files": ["test_item_remove.py"],
                    }
                },
            ],
        ),
        "fixer": FakeAgent(
            "fixer",
            [
                {
                    "final": {
                        "files": ["cart.py"],
                        "status": "FIXED",
                    }
                }
            ],
        ),
    }


@pytest.fixture
def constitution_repository() -> FakeConstitutionRepository:
    return FakeConstitutionRepository("# Project constitution\n\nFollow clean architecture.")


@pytest.fixture
def parser(task: dict[str, Any]) -> FakeTaskParser:
    return FakeTaskParser(task)


@pytest.fixture
def run_command(
    task_repository: FakeTaskRepository,
    constitution_repository: FakeConstitutionRepository,
    parser: FakeTaskParser,
    agents: dict[str, FakeAgent],
) -> TaskRunCommand:
    return TaskRunCommand(
        task_repository=task_repository,
        constitution_repository=constitution_repository,
        task_parser=parser,
        researcher_agent=agents["researcher"],
        implementer_agent=agents["implementer"],
        tester_agent=agents["tester"],
        fixer_agent=agents["fixer"],
    )


# ---------------------------------------------------------------------------
# TaskRunCommand - initialization
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_task_run_returns_task_and_constitution(
    run_command: TaskRunCommand,
    task: dict[str, Any],
) -> None:
    result = await run_command.execute(
        {
            "task_id": "task-1",
        }
    )

    assert result["task_id"] == "task-1"
    assert result["task"] == task
    assert result["constitution"] == ("# Project constitution\n\nFollow clean architecture.")
    assert "results" in result


@pytest.mark.asyncio
async def test_task_run_loads_task_markdown(
    run_command: TaskRunCommand,
    parser: FakeTaskParser,
    task_markdown: str,
) -> None:
    await run_command.execute(
        {
            "task_id": "task-1",
        }
    )

    assert parser.parsed_texts == [task_markdown]


@pytest.mark.asyncio
async def test_task_run_loads_constitution_once(
    run_command: TaskRunCommand,
    constitution_repository: FakeConstitutionRepository,
) -> None:
    await run_command.execute(
        {
            "task_id": "task-1",
        }
    )

    assert constitution_repository.calls == 1


# ---------------------------------------------------------------------------
# TaskRunCommand - researcher
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_task_run_calls_researcher_once(
    run_command: TaskRunCommand,
    agents: dict[str, FakeAgent],
) -> None:
    await run_command.execute(
        {
            "task_id": "task-1",
        }
    )

    researcher = agents["researcher"]

    assert len(researcher.calls) == 1
    assert researcher.calls[0]["task_id"] == "task-1"
    assert researcher.calls[0]["constitution"] == ("# Project constitution\n\nFollow clean architecture.")


@pytest.mark.asyncio
async def test_task_run_initializes_agent_results(
    run_command: TaskRunCommand,
    agents: dict[str, FakeAgent],
) -> None:
    await run_command.execute(
        {
            "task_id": "task-1",
        }
    )

    context = agents["researcher"].calls[0]

    assert context["results"] == {
        Agents.RESEARCHER: {},
        Agents.IMPLEMENTER: {},
        Agents.TESTER: [],
        Agents.FIXER: [],
    }


# ---------------------------------------------------------------------------
# TaskRunCommand - implementer
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_task_run_calls_implementer_for_each_participant(
    run_command: TaskRunCommand,
    agents: dict[str, FakeAgent],
    task: dict[str, Any],
) -> None:
    await run_command.execute(
        {
            "task_id": "task-1",
        }
    )

    implementer = agents["implementer"]

    assert len(implementer.calls) == len(task["participants"])

    assert [call["current_participant"]["fqn"] for call in implementer.calls] == [
        "shop.cart.Cart",
        "shop.cart.Item",
    ]


@pytest.mark.asyncio
async def test_task_run_passes_researcher_result_to_implementer(
    run_command: TaskRunCommand,
    agents: dict[str, FakeAgent],
) -> None:
    await run_command.execute(
        {
            "task_id": "task-1",
        }
    )

    for call in agents["implementer"].calls:
        assert call["results"][Agents.RESEARCHER] == {
            "findings": ["Use a dictionary for cart items"],
        }


@pytest.mark.asyncio
async def test_task_run_stores_implementer_results_by_fqn(
    run_command: TaskRunCommand,
) -> None:
    result = await run_command.execute(
        {
            "task_id": "task-1",
        }
    )

    assert result["results"][Agents.IMPLEMENTER] == {
        "shop.cart.Cart": {
            "final": {
                "files": ["cart.py"],
            }
        },
        "shop.cart.Item": {
            "final": {
                "files": ["item.py"],
            }
        },
    }


# ---------------------------------------------------------------------------
# TaskRunCommand - tester
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_task_run_calls_tester_for_each_participant_and_gherkin(
    run_command: TaskRunCommand,
    agents: dict[str, FakeAgent],
) -> None:
    await run_command.execute(
        {
            "task_id": "task-1",
        }
    )

    tester = agents["tester"]

    assert len(tester.calls) == 4

    assert [
        (
            call["current_participant"]["fqn"],
            call["current_gherkin"]["given"],
        )
        for call in tester.calls
    ] == [
        ("shop.cart.Cart", "An empty cart"),
        ("shop.cart.Cart", "A cart with an item"),
        ("shop.cart.Item", "An empty cart"),
        ("shop.cart.Item", "A cart with an item"),
    ]


@pytest.mark.asyncio
async def test_task_run_passes_implementation_files_to_tester(
    run_command: TaskRunCommand,
    agents: dict[str, FakeAgent],
) -> None:
    await run_command.execute(
        {
            "task_id": "task-1",
        }
    )

    tester = agents["tester"]

    assert [call["implementation_files"] for call in tester.calls] == [
        ["cart.py"],
        ["cart.py"],
        ["item.py"],
        ["item.py"],
    ]


@pytest.mark.asyncio
async def test_task_run_stores_all_tester_results(
    run_command: TaskRunCommand,
) -> None:
    result = await run_command.execute(
        {
            "task_id": "task-1",
        }
    )

    assert result["results"][Agents.TESTER] == [
        {
            "final": {
                "status": "PASSED",
                "files": ["test_cart_add.py"],
            }
        },
        {
            "final": {
                "status": TestResultStatuses.FAILED.value,
                "files": ["test_cart_remove.py"],
            }
        },
        {
            "final": {
                "status": "PASSED",
                "files": ["test_item_add.py"],
            }
        },
        {
            "final": {
                "status": "PASSED",
                "files": ["test_item_remove.py"],
            }
        },
    ]


# ---------------------------------------------------------------------------
# TaskRunCommand - fixer
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_task_run_calls_fixer_only_for_failed_tests(
    run_command: TaskRunCommand,
    agents: dict[str, FakeAgent],
) -> None:
    await run_command.execute(
        {
            "task_id": "task-1",
        }
    )

    fixer = agents["fixer"]

    assert len(fixer.calls) == 1


@pytest.mark.asyncio
async def test_task_run_passes_failed_test_context_to_fixer(
    run_command: TaskRunCommand,
    agents: dict[str, FakeAgent],
) -> None:
    await run_command.execute(
        {
            "task_id": "task-1",
        }
    )

    context = agents["fixer"].calls[0]

    assert context["current_participant"]["fqn"] == "shop.cart.Cart"
    assert context["current_gherkin"]["given"] == "A cart with an item"
    assert context["current_fqn"] == "shop.cart.Cart"
    assert context["implementation_files"] == ["cart.py"]
    assert context["test_files"] == ["test_cart_remove.py"]

    assert context["tester_agent_result"] == {
        "final": {
            "status": TestResultStatuses.FAILED.value,
            "files": ["test_cart_remove.py"],
        }
    }


@pytest.mark.asyncio
async def test_task_run_stores_fixer_results(
    run_command: TaskRunCommand,
) -> None:
    result = await run_command.execute(
        {
            "task_id": "task-1",
        }
    )

    assert result["results"][Agents.FIXER] == [
        {
            "final": {
                "files": ["cart.py"],
                "status": "FIXED",
            }
        }
    ]


@pytest.mark.asyncio
async def test_task_run_does_not_call_fixer_when_all_tests_pass(
    task_repository: FakeTaskRepository,
    constitution_repository: FakeConstitutionRepository,
    parser: FakeTaskParser,
    task: dict[str, Any],
) -> None:
    researcher = FakeAgent(
        "researcher",
        [{"findings": []}],
    )
    implementer = FakeAgent(
        "implementer",
        [
            {"final": {"files": ["cart.py"]}},
            {"final": {"files": ["item.py"]}},
        ],
    )
    tester = FakeAgent(
        "tester",
        [
            {"final": {"status": "PASSED", "files": []}},
            {"final": {"status": "PASSED", "files": []}},
            {"final": {"status": "PASSED", "files": []}},
            {"final": {"status": "PASSED", "files": []}},
        ],
    )
    fixer = FakeAgent("fixer")

    command = TaskRunCommand(
        task_repository=task_repository,
        constitution_repository=constitution_repository,
        task_parser=parser,
        researcher_agent=researcher,
        implementer_agent=implementer,
        tester_agent=tester,
        fixer_agent=fixer,
    )

    result = await command.execute(
        {
            "task_id": "task-1",
        }
    )

    assert fixer.calls == []
    assert result["results"][Agents.FIXER] == []


@pytest.mark.asyncio
async def test_task_run_calls_fixer_for_each_failed_test(
    task_repository: FakeTaskRepository,
    constitution_repository: FakeConstitutionRepository,
    parser: FakeTaskParser,
    task: dict[str, Any],
) -> None:
    researcher = FakeAgent("researcher", [{}])
    implementer = FakeAgent(
        "implementer",
        [
            {"final": {"files": ["cart.py"]}},
            {"final": {"files": ["item.py"]}},
        ],
    )
    tester = FakeAgent(
        "tester",
        [
            {
                "final": {
                    "status": TestResultStatuses.FAILED.value,
                    "files": ["test-1.py"],
                }
            },
            {
                "final": {
                    "status": TestResultStatuses.FAILED.value,
                    "files": ["test-2.py"],
                }
            },
            {
                "final": {
                    "status": "PASSED",
                    "files": [],
                }
            },
            {
                "final": {
                    "status": "PASSED",
                    "files": [],
                }
            },
        ],
    )
    fixer = FakeAgent(
        "fixer",
        [
            {"final": {"files": ["cart.py"]}},
            {"final": {"files": ["cart.py"]}},
        ],
    )

    command = TaskRunCommand(
        task_repository=task_repository,
        constitution_repository=constitution_repository,
        task_parser=parser,
        researcher_agent=researcher,
        implementer_agent=implementer,
        tester_agent=tester,
        fixer_agent=fixer,
    )

    result = await command.execute(
        {
            "task_id": "task-1",
        }
    )

    assert len(fixer.calls) == 2
    assert len(result["results"][Agents.FIXER]) == 2


# ---------------------------------------------------------------------------
# TaskRunCommand - execution order
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_task_run_executes_agents_in_order(
    task_repository: FakeTaskRepository,
    constitution_repository: FakeConstitutionRepository,
    parser: FakeTaskParser,
    task: dict[str, Any],
) -> None:
    events: list[str] = []

    researcher = FakeAgent(
        "researcher",
        [{}],
        events,
    )
    implementer = FakeAgent(
        "implementer",
        [
            {"final": {"files": ["cart.py"]}},
            {"final": {"files": ["item.py"]}},
        ],
        events,
    )
    tester = FakeAgent(
        "tester",
        [
            {"final": {"status": "PASSED", "files": []}},
            {
                "final": {
                    "status": TestResultStatuses.FAILED.value,
                    "files": ["test.py"],
                }
            },
            {"final": {"status": "PASSED", "files": []}},
            {"final": {"status": "PASSED", "files": []}},
        ],
        events,
    )
    fixer = FakeAgent(
        "fixer",
        [{"final": {"files": ["cart.py"]}}],
        events,
    )

    command = TaskRunCommand(
        task_repository=task_repository,
        constitution_repository=constitution_repository,
        task_parser=parser,
        researcher_agent=researcher,
        implementer_agent=implementer,
        tester_agent=tester,
        fixer_agent=fixer,
    )

    await command.execute(
        {
            "task_id": "task-1",
        }
    )

    assert events == [
        "researcher",
        "implementer",
        "tester",
        "tester",
        "fixer",
        "implementer",
        "tester",
        "tester",
    ]
