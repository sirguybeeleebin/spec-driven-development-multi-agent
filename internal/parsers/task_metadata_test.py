import pytest

from internal.parsers.task_metadata import TaskGoalParser, TaskIDParser


@pytest.fixture
def task_id_parser():
    return TaskIDParser()


@pytest.fixture
def task_goal_parser():
    return TaskGoalParser()


# TaskIDParser


def test_task_id_parser_returns_id(task_id_parser):
    task = """# Task

## ID

001_create_user

## Goal

Create a user.
"""

    assert task_id_parser.parse(task) == "001_create_user"


def test_task_id_parser_strips_whitespace(task_id_parser):
    task = """## ID

    001_create_user
"""

    assert task_id_parser.parse(task) == "001_create_user"


def test_task_id_parser_supports_tabs(task_id_parser):
    task = "##\tID\t\n\n\t001_create_user"

    assert task_id_parser.parse(task) == "001_create_user"


def test_task_id_parser_supports_crlf_line_endings(task_id_parser):
    task = "## ID\r\n\r\n001_create_user\r\n"

    assert task_id_parser.parse(task) == "001_create_user"


def test_task_id_parser_ignores_empty_lines_after_heading(task_id_parser):
    task = """## ID


001_create_user
"""

    assert task_id_parser.parse(task) == "001_create_user"


def test_task_id_parser_returns_only_first_line(task_id_parser):
    task = """## ID

001_create_user
Additional text.
"""

    assert task_id_parser.parse(task) == "001_create_user"


@pytest.mark.parametrize(
    "task",
    [
        "",
        "# ID\n\n001_create_user",
        "## Task ID\n\n001_create_user",
        "## Goal\n\nCreate a user.",
        "## ID",
        "## ID\n\n",
    ],
)
def test_task_id_parser_raises_when_id_is_missing(task_id_parser, task):
    with pytest.raises(ValueError, match="Task ID not found"):
        task_id_parser.parse(task)


def test_task_id_parser_does_not_match_heading_without_space(task_id_parser):
    task = """##ID

001_create_user
"""

    with pytest.raises(ValueError, match="Task ID not found"):
        task_id_parser.parse(task)


def test_task_id_parser_does_not_match_different_heading_level(task_id_parser):
    task = """# ID

001_create_user
"""

    with pytest.raises(ValueError, match="Task ID not found"):
        task_id_parser.parse(task)


# TaskGoalParser


def test_task_goal_parser_returns_goal(task_goal_parser):
    task = """# Task

## ID

001_create_user

## Goal

Create a user.

## Participants

UserRepository
"""

    assert task_goal_parser.parse(task) == "Create a user."


def test_task_goal_parser_returns_multiline_goal(task_goal_parser):
    task = """## Goal

Create a user.
Validate the user's data.
Persist the user.

## Participants

UserRepository
"""

    assert task_goal_parser.parse(task) == ("Create a user.\nValidate the user's data.\nPersist the user.")


def test_task_goal_parser_strips_whitespace(task_goal_parser):
    task = """## Goal


    Create a user.


"""

    assert task_goal_parser.parse(task) == "Create a user."


def test_task_goal_parser_returns_none_when_goal_is_missing(task_goal_parser):
    task = """# Task

## ID

001_create_user

## Participants

UserRepository
"""

    assert task_goal_parser.parse(task) is None


def test_task_goal_parser_returns_none_for_empty_goal(task_goal_parser):
    task = """## Goal

## Participants

UserRepository
"""

    assert task_goal_parser.parse(task) is None


def test_task_goal_parser_returns_none_for_whitespace_goal(task_goal_parser):
    task = """## Goal



## Participants

UserRepository
"""

    assert task_goal_parser.parse(task) is None


def test_task_goal_parser_stops_at_next_heading(task_goal_parser):
    task = """## Goal

Create a user.

### Details

Additional details.
"""

    assert task_goal_parser.parse(task) == "Create a user."


def test_task_goal_parser_stops_at_heading_of_any_level(task_goal_parser):
    for level in range(1, 7):
        heading = "#" * level
        task = f"## Goal\n\nCreate a user.\n\n{heading} Participants\n\nUserRepository"

        assert task_goal_parser.parse(task) == "Create a user."


def test_task_goal_parser_does_not_stop_at_seven_hashes(task_goal_parser):
    task = """## Goal

Create a user.

####### Not a heading

Additional details.
"""

    assert task_goal_parser.parse(task) == ("Create a user.\n\n####### Not a heading\n\nAdditional details.")


def test_task_goal_parser_supports_crlf_line_endings(task_goal_parser):
    task = "## Goal\r\n\r\nCreate a user.\r\n\r\n## Participants\r\n"

    assert task_goal_parser.parse(task) == "Create a user."


def test_task_goal_parser_does_not_match_heading_without_space(task_goal_parser):
    task = """##Goal

Create a user.
"""

    assert task_goal_parser.parse(task) is None


def test_task_goal_parser_does_not_match_different_heading_case(task_goal_parser):
    task = """## goal

Create a user.
"""

    assert task_goal_parser.parse(task) is None


def test_task_goal_parser_returns_none_for_empty_task(task_goal_parser):
    assert task_goal_parser.parse("") is None


def test_task_goal_parser_does_not_include_following_section(task_goal_parser):
    task = """## Goal

Create a user.

## Gherkins

Given valid user data
When user is created
Then user exists
"""

    assert task_goal_parser.parse(task) == "Create a user."
