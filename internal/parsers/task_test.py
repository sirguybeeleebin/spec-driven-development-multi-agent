import pytest

from internal.parsers.task import parse_task_goal, parse_task_id

TASK = """\
# Task

## ID

004_checkout_service

## Goal

Turn a list of order lines into a persisted order; plain-dict API.
The caller supplies the order timestamp as a string.

# Participants

## CheckoutService

### FQN

services.checkout::CheckoutService
"""


CRLF_TASK = (
    "# Task\r\n"
    "\r\n"
    "## ID\r\n"
    "\r\n"
    "004_checkout_service\r\n"
    "\r\n"
    "## Goal\r\n"
    "\r\n"
    "Implement checkout.\r\n"
    "Preserve the supplied timestamp.\r\n"
    "\r\n"
    "# Participants\r\n"
)


def test_parse_task_id_returns_id():
    assert parse_task_id(TASK) == "004_checkout_service"


def test_parse_task_id_strips_whitespace():
    task = """\
# Task

## ID

    004_checkout_service

## Goal

Implement checkout.
"""

    assert parse_task_id(task) == "004_checkout_service"


def test_parse_task_id_supports_crlf():
    assert parse_task_id(CRLF_TASK) == "004_checkout_service"


def test_parse_task_id_raises_when_heading_is_missing():
    task = """\
# Task

## Goal

Implement checkout.
"""

    with pytest.raises(ValueError, match="Task ID not found"):
        parse_task_id(task)


def test_parse_task_id_raises_when_value_is_missing():
    task = """\
# Task

## ID

## Goal

Implement checkout.
"""

    with pytest.raises(ValueError, match="Task ID not found"):
        parse_task_id(task)


def test_parse_task_id_does_not_match_bold_heading():
    task = """\
# Task

**## ID**

004_checkout_service
"""

    with pytest.raises(ValueError, match="Task ID not found"):
        parse_task_id(task)


def test_parse_task_goal_returns_goal():
    expected = (
        "Turn a list of order lines into a persisted order; plain-dict API.\n"
        "The caller supplies the order timestamp as a string."
    )

    assert parse_task_goal(TASK) == expected


def test_parse_task_goal_stops_at_next_heading():
    task = """\
# Task

## Goal

Implement checkout.

### Details

This belongs to another section.
"""

    assert parse_task_goal(task) == "Implement checkout."


def test_parse_task_goal_stops_at_heading_of_any_level():
    task = """\
## Goal

Implement checkout.

###### Details

This is not part of the goal.
"""

    assert parse_task_goal(task) == "Implement checkout."


def test_parse_task_goal_preserves_internal_blank_lines():
    task = """\
## Goal

Implement checkout.

Preserve the supplied timestamp.

# Participants
"""

    assert parse_task_goal(task) == ("Implement checkout.\n\nPreserve the supplied timestamp.")


def test_parse_task_goal_supports_crlf():
    assert parse_task_goal(CRLF_TASK) == ("Implement checkout.\nPreserve the supplied timestamp.")


def test_parse_task_goal_returns_none_when_heading_is_missing():
    task = """\
# Task

## ID

004_checkout_service

# Participants
"""

    assert parse_task_goal(task) is None


def test_parse_task_goal_returns_none_when_section_is_empty():
    task = """\
# Task

## Goal

# Participants
"""

    assert parse_task_goal(task) is None


def test_parse_task_goal_returns_none_when_task_is_empty():
    assert parse_task_goal("") is None


def test_parse_task_goal_does_not_match_bold_heading():
    task = """\
**## Goal**

Implement checkout.
"""

    assert parse_task_goal(task) is None
