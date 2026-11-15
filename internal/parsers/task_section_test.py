import pytest

from internal.parsers.task_section import parse_task_section

TASK = """\
# Goal
Implement checkout.
Preserve the supplied timestamp.

# Participants
- CheckoutService
- OrderRepository

# Sequence
CheckoutService calls OrderRepository.
"""

CRLF_TASK = TASK.replace("\n", "\r\n")


def test_parse_task_section_returns_section_content():
    assert parse_task_section(TASK, "Goal") == ("Implement checkout.\nPreserve the supplied timestamp.")


def test_parse_task_section_stops_at_next_heading():
    assert parse_task_section(TASK, "Goal") == ("Implement checkout.\nPreserve the supplied timestamp.")


def test_parse_task_section_supports_headings_of_different_levels():
    task = """\
# Goal
Implement checkout.

## Details
Preserve the supplied timestamp.
### Notes
Do not generate timestamps.

# Participants
- CheckoutService
"""

    assert parse_task_section(task, "Goal") == ("Implement checkout.")


def test_parse_task_section_preserves_internal_blank_lines():
    task = """\
# Goal
Implement checkout.

Preserve the supplied timestamp.

# Participants
- CheckoutService
"""

    assert parse_task_section(task, "Goal") == ("Implement checkout.\n\nPreserve the supplied timestamp.")


def test_parse_task_section_strips_surrounding_whitespace():
    task = """\
# Goal

    Implement checkout.


# Participants
- CheckoutService
"""

    assert parse_task_section(task, "Goal") == "Implement checkout."


def test_parse_task_section_supports_crlf():
    assert parse_task_section(CRLF_TASK, "Goal") == ("Implement checkout.\nPreserve the supplied timestamp.")


def test_parse_task_section_returns_empty_string_when_section_is_missing():
    assert parse_task_section(TASK, "Unknown") == ""


def test_parse_task_section_returns_empty_string_for_empty_section():
    task = """\
# Goal

# Participants
- CheckoutService
"""

    assert parse_task_section(task, "Goal") == ""


def test_parse_task_section_returns_empty_string_for_empty_task():
    assert parse_task_section("", "Goal") == ""


def test_parse_task_section_matches_exact_section_name():
    task = """\
# Goal Details
Additional information.

# Goal
Implement checkout.
"""

    assert parse_task_section(task, "Goal") == "Implement checkout."


def test_parse_task_section_escapes_regex_characters_in_section_name():
    task = """\
# Goal (MVP)
Implement checkout.
"""

    assert parse_task_section(task, "Goal (MVP)") == "Implement checkout."


def test_parse_task_section_does_not_match_bold_heading():
    task = """\
# **Goal**
Implement checkout.
"""

    assert parse_task_section(task, "Goal") == ""


def test_parse_task_section_does_not_match_heading_with_different_case():
    task = """\
# goal
Implement checkout.
"""

    assert parse_task_section(task, "Goal") == ""


@pytest.mark.parametrize("fence", ["```", "~~~"])
def test_parse_task_section_preserves_code_blocks(fence):
    task = f"""\
# Goal
Implement checkout:

{fence}python
def checkout():
    return True
{fence}

# Participants
- CheckoutService
"""

    assert parse_task_section(task, "Goal") == (
        f"Implement checkout:\n\n{fence}python\ndef checkout():\n    return True\n{fence}"
    )
