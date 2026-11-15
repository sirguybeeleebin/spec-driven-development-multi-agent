import pytest

from internal.parsers.task_section import TaskSectionParser


@pytest.fixture
def parser():
    return TaskSectionParser()


def test_parse_returns_section_content(parser):
    task = """# Task

## Goal

Create a user.

## Participants

UserRepository
"""

    assert parser.parse(task, "Goal") == "Create a user."


def test_parse_supports_all_heading_levels(parser):
    for level in range(1, 7):
        heading = "#" * level
        task = f"{heading} Goal\n\nCreate a user."

        assert parser.parse(task, "Goal") == "Create a user."


def test_parse_returns_empty_when_section_is_missing(parser):
    task = """# Task

## Goal

Create a user.
"""

    assert parser.parse(task, "Participants") == ""


def test_parse_returns_empty_for_empty_section(parser):
    task = """# Task

## Goal

## Participants

UserRepository
"""

    assert parser.parse(task, "Goal") == ""


def test_parse_strips_whitespace_from_section_content(parser):
    task = """# Goal


    Create a user.


"""

    assert parser.parse(task, "Goal") == "Create a user."


def test_parse_stops_at_next_heading(parser):
    task = """# Task

## Goal

Create a user.

## Participants

UserRepository
"""

    assert parser.parse(task, "Goal") == "Create a user."


def test_parse_stops_at_heading_of_different_level(parser):
    task = """## Goal

Create a user.

# Participants

UserRepository
"""

    assert parser.parse(task, "Goal") == "Create a user."


def test_parse_does_not_stop_at_heading_with_seven_hashes(parser):
    task = """## Goal

Create a user.

####### Not a heading

Additional content.
"""

    assert parser.parse(task, "Goal") == ("Create a user.\n\n####### Not a heading\n\nAdditional content.")


def test_parse_matches_exact_section_name(parser):
    task = """## Goal

Create a user.

## Goal Details

Additional details.
"""

    assert parser.parse(task, "Goal") == "Create a user."


def test_parse_escapes_regex_characters_in_section_name(parser):
    task = """## Goal (required)

Create a user.
"""

    assert parser.parse(task, "Goal (required)") == "Create a user."


def test_parse_returns_first_matching_section(parser):
    task = """## Goal

First goal.

## Goal

Second goal.
"""

    assert parser.parse(task, "Goal") == "First goal."


def test_parse_supports_crlf_line_endings(parser):
    task = "## Goal\r\n\r\nCreate a user.\r\n\r\n## Participants\r\n"

    assert parser.parse(task, "Goal") == "Create a user."


def test_parse_does_not_match_heading_without_space(parser):
    task = """##Goal

Create a user.
"""

    assert parser.parse(task, "Goal") == ""


def test_parse_does_not_match_heading_with_different_case(parser):
    task = """## goal

Create a user.
"""

    assert parser.parse(task, "Goal") == ""


def test_parse_returns_empty_for_empty_task(parser):
    assert parser.parse("", "Goal") == ""


@pytest.mark.parametrize(
    "section",
    [
        "",
        "Goal",
        "Participants",
        "Sequence",
        "Gherkins",
    ],
)
def test_parse_accepts_section_names(parser, section):
    task = f"## {section}\n\nSection content."

    assert parser.parse(task, section) == "Section content."
