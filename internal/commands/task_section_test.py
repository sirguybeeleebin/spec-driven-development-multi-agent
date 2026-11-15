from unittest.mock import Mock

import pytest

from internal.commands.task_section import CreateTaskSectionCommand
from internal.models import TaskSectionActions
from internal.models.cli import TaskSectionStatuses


@pytest.fixture
def task_section_agent():
    return Mock()


@pytest.fixture
def task_section_repository():
    return Mock()


@pytest.fixture
def command(task_section_agent, task_section_repository):
    return CreateTaskSectionCommand(
        task_section_agent=task_section_agent,
        task_section_repository=task_section_repository,
    )


def test_execute_start(command, task_section_agent, task_section_repository):
    result = command.execute(
        task_id="001_create_user",
        action=TaskSectionActions.START,
        section="task",
    )

    assert result == {
        "status": TaskSectionStatuses.DESCRIPTION_REQUIRED,
        "message": "Describe the task section.",
        "section": "task",
        "item_id": 0,
    }

    task_section_repository.clear.assert_called_once_with(
        task_id="001_create_user",
    )
    task_section_agent.run.assert_not_called()
    task_section_repository.get.assert_not_called()
    task_section_repository.save.assert_not_called()


def test_execute_start_uses_provided_section(
    command,
    task_section_repository,
):
    result = command.execute(
        task_id="001_create_user",
        action=TaskSectionActions.START,
        section="participants",
        item_id=2,
    )

    assert result == {
        "status": TaskSectionStatuses.DESCRIPTION_REQUIRED,
        "message": "Describe the participants section.",
        "section": "participants",
        "item_id": 2,
    }

    task_section_repository.clear.assert_called_once_with(
        task_id="001_create_user",
    )


def test_execute_describe(
    command,
    task_section_agent,
    task_section_repository,
):
    messages = [
        {"role": "system", "content": "System prompt"},
        {"role": "user", "content": "Create a user"},
        {"role": "assistant", "content": "Generated response"},
    ]
    task_section_agent.run.return_value = {
        "final": {
            "content": "Generated content",
        },
        "messages": messages,
        "metrics": [],
    }
    task_section_repository.save.return_value = {
        "content": "Generated content",
        "history": messages[1:],
    }

    result = command.execute(
        task_id="001_create_user",
        action=TaskSectionActions.DESCRIBE,
        section="participants",
        item_id=2,
        comment="Add UserService",
        content="Current content",
    )

    task_section_repository.get.assert_not_called()
    task_section_agent.run.assert_called_once_with(
        task_id="001_create_user",
        section="participants",
        comment="Add UserService",
        content="Current content",
        history=[],
    )
    task_section_repository.save.assert_called_once_with(
        task_id="001_create_user",
        section="participants",
        item_id=2,
        content="Generated content",
        history=messages[1:],
    )

    assert result == {
        "final": {
            "content": "Generated content",
        },
        "messages": messages,
        "metrics": [],
        "status": TaskSectionStatuses.REVIEW_REQUIRED,
        "section": "participants",
        "item_id": 2,
        "content": "Generated content",
        "history": messages[1:],
    }


def test_execute_revise(
    command,
    task_section_agent,
    task_section_repository,
):
    history = [
        {"role": "user", "content": "Previous comment"},
        {"role": "assistant", "content": "Previous response"},
    ]
    messages = [
        {"role": "system", "content": "System prompt"},
        *history,
        {"role": "user", "content": "Add UserService"},
        {"role": "assistant", "content": "Revised response"},
    ]
    task_section_repository.get.return_value = {
        "content": "Previous content",
        "history": history,
    }
    task_section_agent.run.return_value = {
        "final": {
            "content": "Revised content",
        },
        "messages": messages,
        "metrics": [],
    }
    task_section_repository.save.return_value = {
        "content": "Revised content",
        "history": messages[1:],
    }

    result = command.execute(
        task_id="001_create_user",
        action=TaskSectionActions.REVISE,
        section="participants",
        item_id=2,
        comment="Add UserService",
        content="Ignored content",
    )

    task_section_repository.get.assert_called_once_with(
        task_id="001_create_user",
        section="participants",
        item_id=2,
    )
    task_section_agent.run.assert_called_once_with(
        task_id="001_create_user",
        section="participants",
        comment="Add UserService",
        content="Previous content",
        history=history,
    )
    task_section_repository.save.assert_called_once_with(
        task_id="001_create_user",
        section="participants",
        item_id=2,
        content="Revised content",
        history=messages[1:],
    )

    assert result == {
        "final": {
            "content": "Revised content",
        },
        "messages": messages,
        "metrics": [],
        "status": TaskSectionStatuses.REVIEW_REQUIRED,
        "section": "participants",
        "item_id": 2,
        "content": "Revised content",
        "history": messages[1:],
    }


def test_execute_revise_raises_when_section_not_generated(
    command,
    task_section_agent,
    task_section_repository,
):
    task_section_repository.get.return_value = None

    with pytest.raises(
        ValueError,
        match="has not been generated",
    ):
        command.execute(
            task_id="001_create_user",
            action=TaskSectionActions.REVISE,
            section="participants",
            item_id=2,
        )

    task_section_agent.run.assert_not_called()
    task_section_repository.save.assert_not_called()


def test_execute_approve(
    command,
    task_section_repository,
    task_section_agent,
):
    history = [
        {"role": "user", "content": "Describe participant"},
    ]
    task_section_repository.get.return_value = {
        "content": "Current participant",
        "history": history,
    }
    task_section_repository.save.return_value = {
        "content": "Current participant",
        "history": history,
    }

    result = command.execute(
        task_id="001_create_user",
        action=TaskSectionActions.APPROVE,
        section="participants",
        item_id=2,
    )

    task_section_repository.get.assert_called_once_with(
        task_id="001_create_user",
        section="participants",
        item_id=2,
    )
    task_section_repository.save.assert_called_once_with(
        task_id="001_create_user",
        section="participants",
        item_id=2,
        content="Current participant",
        history=history,
    )
    task_section_agent.run.assert_not_called()

    assert result == {
        "status": TaskSectionStatuses.COMPLETED,
        "section": "participants",
        "item_id": 2,
        "content": "Current participant",
        "history": history,
    }


def test_execute_approve_saves_provided_content(
    command,
    task_section_repository,
):
    history = [
        {"role": "user", "content": "Describe participant"},
    ]
    task_section_repository.get.return_value = {
        "content": "Generated content",
        "history": history,
    }
    task_section_repository.save.return_value = {
        "content": "Edited content",
        "history": history,
    }

    result = command.execute(
        task_id="001_create_user",
        action=TaskSectionActions.APPROVE,
        section="participants",
        item_id=1,
        content="Edited content",
    )

    task_section_repository.save.assert_called_once_with(
        task_id="001_create_user",
        section="participants",
        item_id=1,
        content="Edited content",
        history=history,
    )

    assert result == {
        "status": TaskSectionStatuses.COMPLETED,
        "section": "participants",
        "item_id": 1,
        "content": "Edited content",
        "history": history,
    }


def test_execute_approve_uses_saved_content_when_content_is_empty(
    command,
    task_section_repository,
):
    history = [
        {"role": "user", "content": "Describe participant"},
    ]
    task_section_repository.get.return_value = {
        "content": "Generated content",
        "history": history,
    }
    task_section_repository.save.return_value = {
        "content": "Generated content",
        "history": history,
    }

    command.execute(
        task_id="001_create_user",
        action=TaskSectionActions.APPROVE,
        section="participants",
        item_id=1,
    )

    task_section_repository.save.assert_called_once_with(
        task_id="001_create_user",
        section="participants",
        item_id=1,
        content="Generated content",
        history=history,
    )


def test_execute_approve_raises_when_section_not_generated(
    command,
    task_section_repository,
    task_section_agent,
):
    task_section_repository.get.return_value = None

    with pytest.raises(
        ValueError,
        match="has not been generated",
    ):
        command.execute(
            task_id="001_create_user",
            action=TaskSectionActions.APPROVE,
            section="task",
            item_id=0,
        )

    task_section_repository.save.assert_not_called()
    task_section_agent.run.assert_not_called()


def test_execute_raises_for_unsupported_action(command):
    with pytest.raises(ValueError, match="Unsupported task section action"):
        command.execute(
            task_id="001_create_user",
            action="unsupported",
            section="task",
        )
