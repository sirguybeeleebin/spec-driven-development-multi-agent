from __future__ import annotations

from internal.parsers.task import (
    parse_goal,
    parse_task_section,
    parse_user_response,
)


def test_parse_goal_returns_goal() -> None:
    task = """\
# Goal

Implement checkout service.
"""
    assert parse_goal(task) == "Implement checkout service."


def test_parse_goal_supports_different_heading_levels() -> None:
    for level in range(1, 7):
        task = f"""\
{"#" * level} Goal

Implement checkout service.
"""
        assert parse_goal(task) == "Implement checkout service."


def test_parse_goal_strips_whitespace() -> None:
    task = """\
# Goal


    Implement checkout service.


"""
    assert parse_goal(task) == "Implement checkout service."


def test_parse_goal_normalizes_windows_newlines() -> None:
    task = "# Goal\r\n\r\nImplement checkout service.\r\n"
    assert parse_goal(task) == "Implement checkout service."


def test_parse_goal_returns_none_when_heading_missing() -> None:
    task = """\
# Participants

- CheckoutService
"""
    assert parse_goal(task) is None


def test_parse_goal_returns_none_when_content_is_empty() -> None:
    task = """\
# Goal

# Participants

- CheckoutService
"""
    assert parse_goal(task) is None


def test_parse_goal_stops_at_next_heading() -> None:
    task = """\
# Goal

Implement checkout service.

# Participants

- CheckoutService
"""
    assert parse_goal(task) == "Implement checkout service."


def test_parse_goal_stops_at_heading_of_any_level() -> None:
    task = """\
# Goal

Implement checkout service.

## Details

Additional details.
"""
    assert parse_goal(task) == "Implement checkout service."


def test_parse_goal_does_not_match_heading_with_extra_text() -> None:
    task = """\
# Goals

Implement checkout service.
"""
    assert parse_goal(task) is None


def test_parse_task_section_returns_section_content() -> None:
    task = """\
# Goal

Implement checkout service.

# Participants

- CheckoutService

# Sequence

```mermaid
sequenceDiagram
```
"""
    assert parse_task_section(task, "Participants") == "- CheckoutService"


def test_parse_task_section_supports_different_heading_levels() -> None:
    for level in range(1, 7):
        heading = "#" * level
        task = f"""\
{heading} Participants

- CheckoutService
"""
        assert parse_task_section(task, "Participants") == "- CheckoutService"


def test_parse_task_section_stops_at_heading_of_same_level() -> None:
    task = """\
# Participants

- CheckoutService

# Sequence

sequenceDiagram
"""
    assert parse_task_section(task, "Participants") == "- CheckoutService"


def test_parse_task_section_stops_at_heading_of_higher_level() -> None:
    task = """\
## Participants

- CheckoutService

# Sequence

sequenceDiagram
"""
    assert parse_task_section(task, "Participants") == "- CheckoutService"


def test_parse_task_section_does_not_stop_at_lower_level_heading() -> None:
    task = """\
# Participants

- CheckoutService

## Details

Additional details.

# Sequence

sequenceDiagram
"""
    expected = """\
- CheckoutService

## Details

Additional details."""
    assert parse_task_section(task, "Participants") == expected


def test_parse_task_section_returns_empty_when_heading_missing() -> None:
    task = """\
# Goal

Implement checkout service.

# Sequence

sequenceDiagram
"""
    assert parse_task_section(task, "Participants") == ""


def test_parse_task_section_returns_empty_when_content_is_empty() -> None:
    task = """\
# Participants

# Sequence

sequenceDiagram
"""
    assert parse_task_section(task, "Participants") == ""


def test_parse_task_section_strips_whitespace() -> None:
    task = """\
# Participants


    - CheckoutService


"""
    assert parse_task_section(task, "Participants") == "- CheckoutService"


def test_parse_task_section_normalizes_windows_newlines() -> None:
    task = "# Participants\r\n\r\n- CheckoutService\r\n\r\n# Sequence\r\n"
    assert parse_task_section(task, "Participants") == "- CheckoutService"


def test_parse_task_section_escapes_section_name() -> None:
    task = """\
# C++ Components

- CheckoutService
"""
    assert parse_task_section(task, "C++ Components") == "- CheckoutService"


def test_parse_task_section_matches_exact_section_name() -> None:
    task = """\
# Participants Extra

- Something else
"""
    assert parse_task_section(task, "Participants") == ""


def test_parse_task_section_uses_first_matching_section() -> None:
    task = """\
# Participants

- First

# Participants

- Second
"""
    assert parse_task_section(task, "Participants") == "- First"


def test_parse_user_response_strips_whitespace() -> None:
    assert parse_user_response("  Approved.  ") == "Approved."


def test_parse_user_response_strips_newlines() -> None:
    text = """

    Approved.

    """
    assert parse_user_response(text) == "Approved."


def test_parse_user_response_returns_empty_for_whitespace() -> None:
    assert parse_user_response("   \n\t  ") == ""


def test_parse_user_response_preserves_internal_whitespace() -> None:
    text = "First line.\n\nSecond line."
    assert parse_user_response(text) == text


def test_parse_user_response_preserves_internal_content() -> None:
    text = """\
# Goal

Implement checkout service.

- Add checkout validation.
- Return checkout result.
"""
    assert parse_user_response(text) == text.strip()
