import pytest

from internal.parsers.user_response import parse_user_response


def test_parse_user_response_returns_text():
    assert parse_user_response("Implement checkout.") == "Implement checkout."


def test_parse_user_response_strips_leading_whitespace():
    assert parse_user_response("   Implement checkout.") == "Implement checkout."


def test_parse_user_response_strips_trailing_whitespace():
    assert parse_user_response("Implement checkout.   ") == "Implement checkout."


def test_parse_user_response_strips_surrounding_whitespace():
    assert parse_user_response("  \n\tImplement checkout.\n\t  ") == ("Implement checkout.")


def test_parse_user_response_preserves_internal_whitespace():
    assert parse_user_response("Implement  checkout.\nPreserve timestamp.") == (
        "Implement  checkout.\nPreserve timestamp."
    )


def test_parse_user_response_preserves_unicode():
    assert parse_user_response("  Создать заказ.  ") == "Создать заказ."


def test_parse_user_response_returns_empty_string_for_empty_text():
    assert parse_user_response("") == ""


@pytest.mark.parametrize("text", [" ", "\n", "\t", " \n\t "])
def test_parse_user_response_returns_empty_string_for_whitespace(text):
    assert parse_user_response(text) == ""
