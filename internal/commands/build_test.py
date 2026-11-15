from __future__ import annotations

import asyncio
from copy import deepcopy
from pathlib import Path
from unittest.mock import AsyncMock, Mock

import pytest

from internal.commands.build import (
    AddItemCommand,
    ApproveItemCommand,
    ApproveSectionCommand,
    BuildCommand,
    GetStateCommand,
    MessageCommand,
    PreviewCommand,
    SaveCommand,
    SelectItemCommand,
)
from internal.models import TaskSections


def create_writer() -> Mock:
    writer = Mock()
    writer.write = Mock()
    writer.drain = AsyncMock()
    return writer


def create_repository(data: dict | None = None) -> Mock:
    data = data or {}
    repository = Mock()

    async def get(task_id: str, section: TaskSections) -> dict | None:
        return deepcopy(data.get(section))

    repository.get = AsyncMock(side_effect=get)
    repository.save = AsyncMock()

    return repository


def create_approved_sections() -> dict:
    return {
        TaskSections.GOAL: {
            "items": [
                {
                    "id": "goal-1",
                    "current_version": 1,
                    "versions": [
                        {
                            "version": 1,
                            "data": {"description": "Implement a feature"},
                            "approved": True,
                        },
                    ],
                },
            ],
            "current_item_id": "goal-1",
            "approved": True,
        },
        TaskSections.PARTICIPANTS: {
            "items": [
                {
                    "id": "participant-1",
                    "current_version": 1,
                    "versions": [
                        {
                            "version": 1,
                            "data": {
                                "name": "ExampleService",
                                "fqn": "app.services.ExampleService",
                                "role": "Implements the feature",
                                "interface": {
                                    "signature": "def execute() -> None:",
                                    "description": "Executes the operation.",
                                    "steps": [
                                        "Validate input",
                                        "Execute operation",
                                    ],
                                    "returns": None,
                                },
                            },
                            "approved": True,
                        },
                    ],
                },
            ],
            "current_item_id": "participant-1",
            "approved": True,
        },
        TaskSections.SEQUENCE: {
            "items": [
                {
                    "id": "sequence-1",
                    "current_version": 1,
                    "versions": [
                        {
                            "version": 1,
                            "data": (
                                "sequenceDiagram\n"
                                "    Client->>Service: execute()"
                            ),
                            "approved": True,
                        },
                    ],
                },
            ],
            "current_item_id": "sequence-1",
            "approved": True,
        },
        TaskSections.GHERKINS: {
            "items": [
                {
                    "id": "gherkin-1",
                    "current_version": 1,
                    "versions": [
                        {
                            "version": 1,
                            "data": {
                                "name": "Successful execution",
                                "fqns": ["app.services.ExampleService"],
                                "given": ["the service is initialized"],
                                "when": ["the operation is executed"],
                                "then": ["the operation succeeds"],
                            },
                            "approved": True,
                        },
                    ],
                },
            ],
            "current_item_id": "gherkin-1",
            "approved": True,
        },
    }


def test_add_item_creates_item() -> None:
    async def scenario() -> None:
        repository = create_repository()
        writer = create_writer()
        command = AddItemCommand(repository, writer)

        result = await command.execute(
            {
                "task_id": "task-1",
                "section": TaskSections.PARTICIPANTS.value,
            },
        )

        item = result["item"]
        item_id = result["item_id"]

        assert item_id
        assert item == {
            "id": item_id,
            "current_version": 0,
            "versions": [],
        }
        assert result == {
            "task_id": "task-1",
            "section": TaskSections.PARTICIPANTS.value,
            "item_id": item_id,
            "item": item,
        }

        repository.save.assert_awaited_once_with(
            "task-1",
            TaskSections.PARTICIPANTS,
            {
                "items": [item],
                "current_item_id": item_id,
                "approved": False,
            },
        )
        assert writer.write.call_count == 2
        assert writer.drain.await_count == 2

    asyncio.run(scenario())


def test_add_item_rejects_second_item_in_goal_section() -> None:
    async def scenario() -> None:
        section_data = {
            "items": [
                {
                    "id": "goal-1",
                    "current_version": 0,
                    "versions": [],
                },
            ],
            "current_item_id": "goal-1",
            "approved": False,
        }
        repository = create_repository(
            {TaskSections.GOAL: section_data},
        )
        command = AddItemCommand(repository, create_writer())

        with pytest.raises(
            ValueError,
            match="Section supports only one item",
        ):
            await command.execute(
                {
                    "task_id": "task-1",
                    "section": TaskSections.GOAL.value,
                },
            )

        repository.save.assert_not_awaited()

    asyncio.run(scenario())


def test_add_item_rejects_second_item_in_sequence_section() -> None:
    async def scenario() -> None:
        section_data = {
            "items": [
                {
                    "id": "sequence-1",
                    "current_version": 0,
                    "versions": [],
                },
            ],
            "current_item_id": "sequence-1",
            "approved": False,
        }
        repository = create_repository(
            {TaskSections.SEQUENCE: section_data},
        )
        command = AddItemCommand(repository, create_writer())

        with pytest.raises(
            ValueError,
            match="Section supports only one item",
        ):
            await command.execute(
                {
                    "task_id": "task-1",
                    "section": TaskSections.SEQUENCE.value,
                },
            )

        repository.save.assert_not_awaited()

    asyncio.run(scenario())


def test_add_item_rejects_approved_section() -> None:
    async def scenario() -> None:
        repository = create_repository(
            {
                TaskSections.PARTICIPANTS: {
                    "items": [],
                    "current_item_id": None,
                    "approved": True,
                },
            },
        )
        command = AddItemCommand(repository, create_writer())

        with pytest.raises(
            ValueError,
            match="Cannot modify an approved section",
        ):
            await command.execute(
                {
                    "task_id": "task-1",
                    "section": TaskSections.PARTICIPANTS.value,
                },
            )

        repository.save.assert_not_awaited()

    asyncio.run(scenario())


def test_approve_item_approves_current_version() -> None:
    async def scenario() -> None:
        section_data = {
            "items": [
                {
                    "id": "participant-1",
                    "current_version": 1,
                    "versions": [
                        {
                            "version": 1,
                            "data": {"name": "ExampleService"},
                            "approved": False,
                        },
                    ],
                },
            ],
            "current_item_id": "participant-1",
            "approved": False,
        }
        repository = create_repository(
            {TaskSections.PARTICIPANTS: section_data},
        )
        writer = create_writer()
        command = ApproveItemCommand(repository, writer)

        result = await command.execute(
            {
                "task_id": "task-1",
                "item_id": "participant-1",
            },
        )

        assert result["item_id"] == "participant-1"
        assert result["section"] == TaskSections.PARTICIPANTS.value
        assert result["version"]["approved"] is True

        repository.save.assert_awaited_once()
        saved_data = repository.save.await_args.args[2]
        assert saved_data["items"][0]["versions"][0]["approved"] is True
        assert writer.drain.await_count == 2

    asyncio.run(scenario())


def test_approve_item_raises_when_item_does_not_exist() -> None:
    async def scenario() -> None:
        repository = create_repository(
            {
                TaskSections.PARTICIPANTS: {
                    "items": [],
                    "current_item_id": None,
                    "approved": False,
                },
            },
        )
        command = ApproveItemCommand(repository, create_writer())

        with pytest.raises(
            ValueError,
            match="Item does not exist: missing",
        ):
            await command.execute(
                {
                    "task_id": "task-1",
                    "item_id": "missing",
                },
            )

        repository.save.assert_not_awaited()

    asyncio.run(scenario())


def test_approve_item_raises_when_item_has_no_version() -> None:
    async def scenario() -> None:
        repository = create_repository(
            {
                TaskSections.PARTICIPANTS: {
                    "items": [
                        {
                            "id": "participant-1",
                            "current_version": 0,
                            "versions": [],
                        },
                    ],
                    "current_item_id": "participant-1",
                    "approved": False,
                },
            },
        )
        command = ApproveItemCommand(repository, create_writer())

        with pytest.raises(
            ValueError,
            match="Cannot approve an item without a version",
        ):
            await command.execute(
                {
                    "task_id": "task-1",
                    "item_id": "participant-1",
                },
            )

        repository.save.assert_not_awaited()

    asyncio.run(scenario())


def test_approve_section_approves_section() -> None:
    async def scenario() -> None:
        section_data = {
            "items": [
                {
                    "id": "participant-1",
                    "current_version": 1,
                    "versions": [
                        {
                            "version": 1,
                            "data": {"name": "ExampleService"},
                            "approved": True,
                        },
                    ],
                },
            ],
            "current_item_id": "participant-1",
            "approved": False,
        }
        repository = create_repository(
            {TaskSections.PARTICIPANTS: section_data},
        )
        writer = create_writer()
        command = ApproveSectionCommand(repository, writer)

        result = await command.execute(
            {
                "task_id": "task-1",
                "section": TaskSections.PARTICIPANTS.value,
            },
        )

        assert result == {
            "task_id": "task-1",
            "section": TaskSections.PARTICIPANTS.value,
            "approved": True,
        }
        repository.save.assert_awaited_once()
        assert repository.save.await_args.args[2]["approved"] is True
        assert writer.drain.await_count == 2

    asyncio.run(scenario())


def test_approve_section_rejects_missing_section() -> None:
    async def scenario() -> None:
        repository = create_repository()
        command = ApproveSectionCommand(repository, create_writer())

        with pytest.raises(
            ValueError,
            match="Section does not exist",
        ):
            await command.execute(
                {
                    "task_id": "task-1",
                    "section": TaskSections.PARTICIPANTS.value,
                },
            )

        repository.save.assert_not_awaited()

    asyncio.run(scenario())


def test_approve_section_rejects_empty_section() -> None:
    async def scenario() -> None:
        repository = create_repository(
            {
                TaskSections.PARTICIPANTS: {
                    "items": [],
                    "current_item_id": None,
                    "approved": False,
                },
            },
        )
        command = ApproveSectionCommand(repository, create_writer())

        with pytest.raises(
            ValueError,
            match="Cannot approve an empty section",
        ):
            await command.execute(
                {
                    "task_id": "task-1",
                    "section": TaskSections.PARTICIPANTS.value,
                },
            )

        repository.save.assert_not_awaited()

    asyncio.run(scenario())


def test_approve_section_rejects_unapproved_item() -> None:
    async def scenario() -> None:
        repository = create_repository(
            {
                TaskSections.PARTICIPANTS: {
                    "items": [
                        {
                            "id": "participant-1",
                            "current_version": 1,
                            "versions": [
                                {
                                    "version": 1,
                                    "data": {},
                                    "approved": False,
                                },
                            ],
                        },
                    ],
                    "current_item_id": "participant-1",
                    "approved": False,
                },
            },
        )
        command = ApproveSectionCommand(repository, create_writer())

        with pytest.raises(
            ValueError,
            match="Item is not approved: participant-1",
        ):
            await command.execute(
                {
                    "task_id": "task-1",
                    "section": TaskSections.PARTICIPANTS.value,
                },
            )

        repository.save.assert_not_awaited()

    asyncio.run(scenario())


def test_build_returns_task_sections() -> None:
    async def scenario() -> None:
        repository = create_repository(create_approved_sections())
        writer = create_writer()
        command = BuildCommand(repository, writer)

        result = await command.execute({"task_id": "task-1"})

        assert result == {
            "task_id": "task-1",
            "sections": {
                "ID": "task-1",
                "Goal": {"description": "Implement a feature"},
                "Participants": [
                    {
                        "name": "ExampleService",
                        "fqn": "app.services.ExampleService",
                        "role": "Implements the feature",
                        "interface": {
                            "signature": "def execute() -> None:",
                            "description": "Executes the operation.",
                            "steps": [
                                "Validate input",
                                "Execute operation",
                            ],
                            "returns": None,
                        },
                    },
                ],
                "Sequence": (
                    "sequenceDiagram\n"
                    "    Client->>Service: execute()"
                ),
                "Gherkins": [
                    {
                        "name": "Successful execution",
                        "fqns": ["app.services.ExampleService"],
                        "given": ["the service is initialized"],
                        "when": ["the operation is executed"],
                        "then": ["the operation succeeds"],
                    },
                ],
            },
        }
        assert repository.get.await_count == len(TaskSections) - 1
        assert writer.drain.await_count == 2

    asyncio.run(scenario())


def test_build_rejects_unapproved_section() -> None:
    async def scenario() -> None:
        sections = create_approved_sections()
        sections[TaskSections.GOAL]["approved"] = False
        repository = create_repository(sections)
        command = BuildCommand(repository, create_writer())

        with pytest.raises(
            ValueError,
            match="Section is not approved: Goal",
        ):
            await command.execute({"task_id": "task-1"})

    asyncio.run(scenario())


def test_build_rejects_unapproved_item() -> None:
    async def scenario() -> None:
        sections = create_approved_sections()
        sections[TaskSections.GOAL]["items"][0]["versions"][0]["approved"] = False
        repository = create_repository(sections)
        command = BuildCommand(repository, create_writer())

        with pytest.raises(
            ValueError,
            match="Item is not approved: goal-1",
        ):
            await command.execute({"task_id": "task-1"})

    asyncio.run(scenario())


def test_get_state_returns_existing_and_empty_sections() -> None:
    async def scenario() -> None:
        goal_data = {
            "items": [
                {
                    "id": "goal-1",
                    "current_version": 1,
                    "versions": [],
                },
            ],
            "current_item_id": "goal-1",
            "approved": False,
        }
        repository = create_repository(
            {TaskSections.GOAL: goal_data},
        )
        writer = create_writer()
        command = GetStateCommand(repository, writer)

        result = await command.execute({"task_id": "task-1"})

        assert result["task_id"] == "task-1"
        assert result["sections"][TaskSections.GOAL.value] == goal_data

        for section in TaskSections:
            if section in {TaskSections.ID, TaskSections.GOAL}:
                continue

            assert result["sections"][section.value] == {
                "items": [],
                "current_item_id": None,
                "approved": False,
            }

        assert repository.get.await_count == len(TaskSections) - 1
        assert writer.drain.await_count == 2

    asyncio.run(scenario())


def test_message_creates_new_version() -> None:
    async def scenario() -> None:
        section_data = {
            "items": [
                {
                    "id": "participant-1",
                    "current_version": 0,
                    "versions": [],
                },
            ],
            "current_item_id": "participant-1",
            "approved": False,
        }
        repository = create_repository(
            {TaskSections.PARTICIPANTS: section_data},
        )
        agent = Mock()
        agent.run = AsyncMock(
            return_value={
                "final": {"name": "ExampleService"},
                "messages": [
                    {
                        "role": "user",
                        "content": "Create a service",
                    },
                    {
                        "role": "assistant",
                        "content": "Created a service",
                    },
                ],
            },
        )
        writer = create_writer()
        command = MessageCommand(repository, agent, writer)

        result = await command.execute(
            {
                "task_id": "task-1",
                "section": TaskSections.PARTICIPANTS.value,
                "message": "Create a service",
            },
        )

        expected_version = {
            "version": 1,
            "data": {"name": "ExampleService"},
            "history": [
                {
                    "role": "user",
                    "content": "Create a service",
                },
                {
                    "role": "assistant",
                    "content": "Created a service",
                },
            ],
            "approved": False,
        }

        assert result["version"] == expected_version
        assert result["item"]["current_version"] == 1

        agent.run.assert_awaited_once_with(
            {
                "task_id": "task-1",
                "section": TaskSections.PARTICIPANTS.value,
                "item_id": "participant-1",
                "message": "Create a service",
                "content": {},
                "history": [],
            },
        )

        repository.save.assert_awaited_once()
        saved_data = repository.save.await_args.args[2]
        assert saved_data["items"][0]["versions"] == [expected_version]
        assert writer.drain.await_count == 2

    asyncio.run(scenario())


def test_message_passes_current_version_data_and_history_to_agent() -> None:
    async def scenario() -> None:
        current_data = {"name": "ExampleService"}
        current_history = [
            {
                "role": "user",
                "content": "Create a service",
            },
        ]
        repository = create_repository(
            {
                TaskSections.PARTICIPANTS: {
                    "items": [
                        {
                            "id": "participant-1",
                            "current_version": 1,
                            "versions": [
                                {
                                    "version": 1,
                                    "data": current_data,
                                    "history": current_history,
                                    "approved": False,
                                },
                            ],
                        },
                    ],
                    "current_item_id": "participant-1",
                    "approved": False,
                },
            },
        )
        agent = Mock()
        agent.run = AsyncMock(
            return_value={
                "final": {"name": "UpdatedService"},
                "messages": [],
            },
        )
        command = MessageCommand(repository, agent, create_writer())

        await command.execute(
            {
                "task_id": "task-1",
                "section": TaskSections.PARTICIPANTS.value,
                "message": "Update the service",
            },
        )

        agent.run.assert_awaited_once_with(
            {
                "task_id": "task-1",
                "section": TaskSections.PARTICIPANTS.value,
                "item_id": "participant-1",
                "message": "Update the service",
                "content": current_data,
                "history": current_history,
            },
        )

    asyncio.run(scenario())


def test_message_rejects_empty_message() -> None:
    async def scenario() -> None:
        repository = create_repository(
            {
                TaskSections.PARTICIPANTS: {
                    "items": [
                        {
                            "id": "participant-1",
                            "current_version": 0,
                            "versions": [],
                        },
                    ],
                    "current_item_id": "participant-1",
                    "approved": False,
                },
            },
        )
        agent = Mock()
        agent.run = AsyncMock()
        command = MessageCommand(repository, agent, create_writer())

        with pytest.raises(
            ValueError,
            match="Message cannot be empty",
        ):
            await command.execute(
                {
                    "task_id": "task-1",
                    "section": TaskSections.PARTICIPANTS.value,
                    "message": "   ",
                },
            )

        agent.run.assert_not_awaited()
        repository.get.assert_not_awaited()
        repository.save.assert_not_awaited()

    asyncio.run(scenario())


def test_message_rejects_missing_section() -> None:
    async def scenario() -> None:
        repository = create_repository()
        agent = Mock()
        agent.run = AsyncMock()
        command = MessageCommand(repository, agent, create_writer())

        with pytest.raises(
            ValueError,
            match="Section does not exist",
        ):
            await command.execute(
                {
                    "task_id": "task-1",
                    "section": TaskSections.PARTICIPANTS.value,
                    "message": "Create a service",
                },
            )

        agent.run.assert_not_awaited()
        repository.save.assert_not_awaited()

    asyncio.run(scenario())


def test_message_rejects_missing_selected_item() -> None:
    async def scenario() -> None:
        repository = create_repository(
            {
                TaskSections.PARTICIPANTS: {
                    "items": [],
                    "current_item_id": None,
                    "approved": False,
                },
            },
        )
        agent = Mock()
        agent.run = AsyncMock()
        command = MessageCommand(repository, agent, create_writer())

        with pytest.raises(
            ValueError,
            match="No item is selected",
        ):
            await command.execute(
                {
                    "task_id": "task-1",
                    "section": TaskSections.PARTICIPANTS.value,
                    "message": "Create a service",
                },
            )

        agent.run.assert_not_awaited()
        repository.save.assert_not_awaited()

    asyncio.run(scenario())


def test_message_rejects_approved_section() -> None:
    async def scenario() -> None:
        repository = create_repository(
            {
                TaskSections.PARTICIPANTS: {
                    "items": [
                        {
                            "id": "participant-1",
                            "current_version": 1,
                            "versions": [
                                {
                                    "version": 1,
                                    "data": {},
                                    "history": [],
                                    "approved": False,
                                },
                            ],
                        },
                    ],
                    "current_item_id": "participant-1",
                    "approved": True,
                },
            },
        )
        agent = Mock()
        agent.run = AsyncMock()
        command = MessageCommand(repository, agent, create_writer())

        with pytest.raises(
            ValueError,
            match="Cannot modify an approved section",
        ):
            await command.execute(
                {
                    "task_id": "task-1",
                    "section": TaskSections.PARTICIPANTS.value,
                    "message": "Update the service",
                },
            )

        agent.run.assert_not_awaited()
        repository.save.assert_not_awaited()

    asyncio.run(scenario())


def test_message_rejects_approved_item() -> None:
    async def scenario() -> None:
        repository = create_repository(
            {
                TaskSections.PARTICIPANTS: {
                    "items": [
                        {
                            "id": "participant-1",
                            "current_version": 1,
                            "versions": [
                                {
                                    "version": 1,
                                    "data": {},
                                    "history": [],
                                    "approved": True,
                                },
                            ],
                        },
                    ],
                    "current_item_id": "participant-1",
                    "approved": False,
                },
            },
        )
        agent = Mock()
        agent.run = AsyncMock()
        command = MessageCommand(repository, agent, create_writer())

        with pytest.raises(
            ValueError,
            match="Cannot modify an approved item",
        ):
            await command.execute(
                {
                    "task_id": "task-1",
                    "section": TaskSections.PARTICIPANTS.value,
                    "message": "Update the service",
                },
            )

        agent.run.assert_not_awaited()
        repository.save.assert_not_awaited()

    asyncio.run(scenario())


def test_message_rejects_non_dictionary_agent_result() -> None:
    async def scenario() -> None:
        repository = create_repository(
            {
                TaskSections.PARTICIPANTS: {
                    "items": [
                        {
                            "id": "participant-1",
                            "current_version": 0,
                            "versions": [],
                        },
                    ],
                    "current_item_id": "participant-1",
                    "approved": False,
                },
            },
        )
        agent = Mock()
        agent.run = AsyncMock(
            return_value={
                "final": "not a dictionary",
                "messages": [],
            },
        )
        command = MessageCommand(repository, agent, create_writer())

        with pytest.raises(
            TypeError,
            match="Agent final response must be a dictionary",
        ):
            await command.execute(
                {
                    "task_id": "task-1",
                    "section": TaskSections.PARTICIPANTS.value,
                    "message": "Create a service",
                },
            )

        repository.save.assert_not_awaited()

    asyncio.run(scenario())


def test_message_rejects_non_list_agent_messages() -> None:
    async def scenario() -> None:
        repository = create_repository(
            {
                TaskSections.PARTICIPANTS: {
                    "items": [
                        {
                            "id": "participant-1",
                            "current_version": 0,
                            "versions": [],
                        },
                    ],
                    "current_item_id": "participant-1",
                    "approved": False,
                },
            },
        )
        agent = Mock()
        agent.run = AsyncMock(
            return_value={
                "final": {"name": "ExampleService"},
                "messages": "not a list",
            },
        )
        command = MessageCommand(repository, agent, create_writer())

        with pytest.raises(
            TypeError,
            match="Agent messages must be a list",
        ):
            await command.execute(
                {
                    "task_id": "task-1",
                    "section": TaskSections.PARTICIPANTS.value,
                    "message": "Create a service",
                },
            )

        repository.save.assert_not_awaited()

    asyncio.run(scenario())


def test_select_item_changes_current_item() -> None:
    async def scenario() -> None:
        section_data = {
            "items": [
                {
                    "id": "participant-1",
                    "current_version": 1,
                    "versions": [],
                },
                {
                    "id": "participant-2",
                    "current_version": 1,
                    "versions": [],
                },
            ],
            "current_item_id": "participant-1",
            "approved": False,
        }
        repository = create_repository(
            {TaskSections.PARTICIPANTS: section_data},
        )
        writer = create_writer()
        command = SelectItemCommand(repository, writer)

        result = await command.execute(
            {
                "task_id": "task-1",
                "item_id": "participant-2",
            },
        )

        assert result["task_id"] == "task-1"
        assert result["section"] == TaskSections.PARTICIPANTS.value
        assert result["item_id"] == "participant-2"
        assert result["item"]["id"] == "participant-2"

        saved_data = repository.save.await_args.args[2]
        assert saved_data["current_item_id"] == "participant-2"
        assert writer.drain.await_count == 2

    asyncio.run(scenario())


def test_select_item_searches_all_sections() -> None:
    async def scenario() -> None:
        goal_data = {
            "items": [],
            "current_item_id": None,
            "approved": False,
        }
        participant_data = {
            "items": [
                {
                    "id": "participant-1",
                    "current_version": 1,
                    "versions": [],
                },
            ],
            "current_item_id": None,
            "approved": False,
        }
        repository = create_repository(
            {
                TaskSections.GOAL: goal_data,
                TaskSections.PARTICIPANTS: participant_data,
            },
        )
        command = SelectItemCommand(repository, create_writer())

        result = await command.execute(
            {
                "task_id": "task-1",
                "item_id": "participant-1",
            },
        )

        assert result["section"] == TaskSections.PARTICIPANTS.value
        assert result["item_id"] == "participant-1"
        repository.save.assert_awaited_once()

    asyncio.run(scenario())


def test_select_item_raises_when_item_does_not_exist() -> None:
    async def scenario() -> None:
        repository = create_repository(
            {
                TaskSections.PARTICIPANTS: {
                    "items": [],
                    "current_item_id": None,
                    "approved": False,
                },
            },
        )
        command = SelectItemCommand(repository, create_writer())

        with pytest.raises(
            ValueError,
            match="Item does not exist: missing",
        ):
            await command.execute(
                {
                    "task_id": "task-1",
                    "item_id": "missing",
                },
            )

        repository.save.assert_not_awaited()

    asyncio.run(scenario())


def test_preview_generates_markdown() -> None:
    async def scenario() -> None:
        repository = create_repository(create_approved_sections())
        writer = create_writer()
        command = PreviewCommand(repository, writer)

        result = await command.execute({"task_id": "task-1"})

        content = result["content"]

        assert result["task_id"] == "task-1"
        assert "# ID\n\ntask-1" in content
        assert "# Goal\n\nImplement a feature" in content
        assert "## ExampleService" in content
        assert "app.services.ExampleService" in content
        assert "def execute() -> None:" in content
        assert "sequenceDiagram" in content
        assert "```mermaid" in content
        assert "## Scenario: Successful execution" in content
        assert "Given the service is initialized" in content
        assert "When the operation is executed" in content
        assert "Then the operation succeeds" in content
        assert content.endswith("\n")
        assert writer.drain.await_count == 2

    asyncio.run(scenario())


def test_preview_rejects_unapproved_section() -> None:
    async def scenario() -> None:
        sections = create_approved_sections()
        sections[TaskSections.GOAL]["approved"] = False
        repository = create_repository(sections)
        command = PreviewCommand(repository, create_writer())

        with pytest.raises(
            ValueError,
            match="Section is not approved: Goal",
        ):
            await command.execute({"task_id": "task-1"})

    asyncio.run(scenario())


def test_preview_rejects_unapproved_item() -> None:
    async def scenario() -> None:
        sections = create_approved_sections()
        sections[TaskSections.GHERKINS]["items"][0]["versions"][0]["approved"] = False
        repository = create_repository(sections)
        command = PreviewCommand(repository, create_writer())

        with pytest.raises(
            ValueError,
            match="Item is not approved: gherkin-1",
        ):
            await command.execute({"task_id": "task-1"})

    asyncio.run(scenario())


def test_save_saves_generated_markdown() -> None:
    async def scenario() -> None:
        repository = create_repository(create_approved_sections())
        task_repository = Mock()
        task_repository.save = AsyncMock(
            return_value=Path("/project/tasks/task-1.md"),
        )
        writer = create_writer()
        command = SaveCommand(repository, task_repository, writer)

        result = await command.execute({"task_id": "task-1"})

        assert result == {
            "task_id": "task-1",
            "path": "/project/tasks/task-1.md",
        }

        task_repository.save.assert_awaited_once()
        task_id, content = task_repository.save.await_args.args

        assert task_id == "task-1"
        assert content.startswith("# ID\n\ntask-1\n")
        assert "# Goal\n\nImplement a feature" in content
        assert "## ExampleService" in content
        assert "```mermaid" in content
        assert "## Scenario: Successful execution" in content
        assert content.endswith("\n")
        assert writer.drain.await_count == 2

    asyncio.run(scenario())


def test_save_does_not_save_when_section_is_not_approved() -> None:
    async def scenario() -> None:
        sections = create_approved_sections()
        sections[TaskSections.GHERKINS]["approved"] = False
        repository = create_repository(sections)
        task_repository = Mock()
        task_repository.save = AsyncMock()
        command = SaveCommand(
            repository,
            task_repository,
            create_writer(),
        )

        with pytest.raises(
            ValueError,
            match="Section is not approved: Gherkins",
        ):
            await command.execute({"task_id": "task-1"})

        task_repository.save.assert_not_awaited()

    asyncio.run(scenario())


def test_save_does_not_save_when_item_is_not_approved() -> None:
    async def scenario() -> None:
        sections = create_approved_sections()
        sections[TaskSections.PARTICIPANTS]["items"][0]["versions"][0]["approved"] = False
        repository = create_repository(sections)
        task_repository = Mock()
        task_repository.save = AsyncMock()
        command = SaveCommand(
            repository,
            task_repository,
            create_writer(),
        )

        with pytest.raises(
            ValueError,
            match="Item is not approved: participant-1",
        ):
            await command.execute({"task_id": "task-1"})

        task_repository.save.assert_not_awaited()

    asyncio.run(scenario())