from __future__ import annotations

from copy import deepcopy
from unittest.mock import AsyncMock

import pytest

from internal.commands.builder import (
    BuilderAddItemCommand,
    BuilderApproveItemCommand,
    BuilderApproveSectionCommand,
    BuilderDeleteItemCommand,
    BuilderGetStateCommand,
    BuilderMessageCommand,
    BuilderSaveCommand,
    BuilderSelectItemCommand,
)


@pytest.fixture
def state() -> dict:
    return {
        "sections": {
            "goal": {
                "items": [
                    {
                        "id": "item-1",
                        "versions": [
                            {
                                "version": 1,
                                "content": "First version",
                                "approved": False,
                            },
                            {
                                "version": 2,
                                "content": "Second version",
                                "approved": False,
                            },
                        ],
                        "current_version": 2,
                        "selected": False,
                    },
                    {
                        "id": "item-2",
                        "versions": [
                            {
                                "version": 1,
                                "content": "Another item",
                                "approved": False,
                            },
                        ],
                        "current_version": 1,
                        "selected": False,
                    },
                ],
            },
            "participants": {
                "items": [],
            },
        },
    }


@pytest.fixture
def repository(state: dict) -> AsyncMock:
    repository = AsyncMock()
    repository.get.return_value = deepcopy(state)
    return repository


@pytest.fixture
def agent() -> AsyncMock:
    agent = AsyncMock()
    agent.run.return_value = {
        "final": {
            "summary": "Updated section",
        },
    }
    return agent


@pytest.mark.asyncio
async def test_builder_add_item(
    repository: AsyncMock,
) -> None:
    item = {
        "id": "item-3",
        "versions": [
            {
                "version": 1,
                "content": "New item",
                "approved": False,
            },
        ],
        "current_version": 1,
        "selected": False,
    }

    command = BuilderAddItemCommand(repository)

    result = await command.execute(
        {
            "task_id": "task-1",
            "section": "goal",
            "item": item,
        },
    )

    state = repository.get.return_value

    assert result == {
        "task_id": "task-1",
        "section": "goal",
        "item": item,
    }

    assert state["sections"]["goal"]["items"][-1] == item

    repository.get.assert_awaited_once_with("task-1")
    repository.save.assert_awaited_once_with("task-1", state)


@pytest.mark.asyncio
async def test_builder_approve_item(
    repository: AsyncMock,
) -> None:
    command = BuilderApproveItemCommand(repository)

    result = await command.execute(
        {
            "task_id": "task-1",
            "section": "goal",
            "item_id": "item-1",
        },
    )

    state = repository.get.return_value
    item = state["sections"]["goal"]["items"][0]

    assert result == {
        "task_id": "task-1",
        "section": "goal",
        "item_id": "item-1",
        "version": 2,
        "approved": True,
    }

    assert item["versions"][0]["approved"] is False
    assert item["versions"][1]["approved"] is True

    repository.get.assert_awaited_once_with("task-1")
    repository.save.assert_awaited_once_with("task-1", state)


@pytest.mark.asyncio
async def test_builder_approve_section(
    repository: AsyncMock,
) -> None:
    command = BuilderApproveSectionCommand(repository)

    result = await command.execute(
        {
            "task_id": "task-1",
            "section": "goal",
        },
    )

    state = repository.get.return_value
    items = state["sections"]["goal"]["items"]

    assert result == {
        "task_id": "task-1",
        "section": "goal",
        "approved": True,
    }

    assert items[0]["versions"][0]["approved"] is False
    assert items[0]["versions"][1]["approved"] is True
    assert items[1]["versions"][0]["approved"] is True

    repository.get.assert_awaited_once_with("task-1")
    repository.save.assert_awaited_once_with("task-1", state)


@pytest.mark.asyncio
async def test_builder_delete_item(
    repository: AsyncMock,
) -> None:
    command = BuilderDeleteItemCommand(repository)

    result = await command.execute(
        {
            "task_id": "task-1",
            "section": "goal",
            "item_id": "item-1",
        },
    )

    state = repository.get.return_value
    items = state["sections"]["goal"]["items"]

    assert result == {
        "task_id": "task-1",
        "section": "goal",
        "item_id": "item-1",
        "deleted": True,
    }

    assert len(items) == 1
    assert items[0]["id"] == "item-2"

    repository.get.assert_awaited_once_with("task-1")
    repository.save.assert_awaited_once_with("task-1", state)


@pytest.mark.asyncio
async def test_builder_get_state(
    repository: AsyncMock,
) -> None:
    expected_state = repository.get.return_value
    command = BuilderGetStateCommand(repository)

    result = await command.execute(
        {
            "task_id": "task-1",
        },
    )

    assert result == {
        "task_id": "task-1",
        "state": expected_state,
    }

    repository.get.assert_awaited_once_with("task-1")
    repository.save.assert_not_awaited()


@pytest.mark.asyncio
async def test_builder_message(
    repository: AsyncMock,
    agent: AsyncMock,
) -> None:
    expected_state = repository.get.return_value
    command = BuilderMessageCommand(repository, agent)

    result = await command.execute(
        {
            "task_id": "task-1",
            "section": "goal",
            "message": "Improve the goal",
        },
    )

    assert result == {
        "final": {
            "summary": "Updated section",
        },
    }

    agent.run.assert_awaited_once_with(
        {
            "task_id": "task-1",
            "state": expected_state,
            "section": "goal",
            "message": "Improve the goal",
        },
    )

    repository.get.assert_awaited_once_with("task-1")
    repository.save.assert_not_awaited()


@pytest.mark.asyncio
async def test_builder_save(
    repository: AsyncMock,
) -> None:
    data = {
        "sections": {
            "goal": {
                "items": [],
            },
        },
    }

    command = BuilderSaveCommand(repository)

    result = await command.execute(
        {
            "task_id": "task-1",
            "data": data,
        },
    )

    assert result == {
        "task_id": "task-1",
        "saved": True,
    }

    repository.save.assert_awaited_once_with("task-1", data)
    repository.get.assert_not_awaited()


@pytest.mark.asyncio
async def test_builder_select_item(
    repository: AsyncMock,
) -> None:
    command = BuilderSelectItemCommand(repository)

    result = await command.execute(
        {
            "task_id": "task-1",
            "section": "goal",
            "item_id": "item-1",
        },
    )

    state = repository.get.return_value
    items = state["sections"]["goal"]["items"]

    assert result == {
        "task_id": "task-1",
        "section": "goal",
        "item_id": "item-1",
        "selected": True,
    }

    assert items[0]["selected"] is True
    assert items[1]["selected"] is False

    repository.get.assert_awaited_once_with("task-1")
    repository.save.assert_awaited_once_with("task-1", state)
