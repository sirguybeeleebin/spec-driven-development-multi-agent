import pytest

from internal.parsers.user_response import UserResponseParser


@pytest.fixture
def parser():
    return UserResponseParser()


def test_parse_returns_text(parser):
    assert parser.parse("Hello, world!") == "Hello, world!"


def test_parse_strips_leading_whitespace(parser):
    assert parser.parse("   Hello, world!") == "Hello, world!"


def test_parse_strips_trailing_whitespace(parser):
    assert parser.parse("Hello, world!   ") == "Hello, world!"


def test_parse_strips_leading_and_trailing_whitespace(parser):
    assert parser.parse("  Hello, world!  ") == "Hello, world!"


def test_parse_preserves_internal_whitespace(parser):
    text = "Hello,\n\n    world!"

    assert parser.parse(text) == text


def test_parse_preserves_internal_newlines(parser):
    text = "First line\nSecond line\nThird line"

    assert parser.parse(text) == text


def test_parse_returns_empty_string_for_empty_input(parser):
    assert parser.parse("") == ""


@pytest.mark.parametrize(
    "text",
    [
        " ",
        "\t",
        "\n",
        "\r\n",
        " \t\n\r ",
    ],
)
def test_parse_returns_empty_string_for_whitespace_only_input(parser, text):
    assert parser.parse(text) == ""


def test_parse_preserves_non_whitespace_characters(parser):
    text = "  {'key': 'value'}  "

    assert parser.parse(text) == "{'key': 'value'}"
