import pytest

from internal.parsers.sequence import (
    parse_sequence_code,
    parse_sequence_language,
)

SEQUENCE = """\
# Task

## Goal

Implement checkout.

# Sequence

```mermaid
sequenceDiagram
    actor Caller
    participant S as CheckoutService

    Caller->>S: checkout()
    S-->>Caller: result
```

# Gherkins

## Scenario: checkout
"""


def test_parse_sequence_language_returns_language():
    assert parse_sequence_language(SEQUENCE) == "mermaid"


def test_parse_sequence_code_returns_code():
    expected = """\
sequenceDiagram
    actor Caller
    participant S as CheckoutService

    Caller->>S: checkout()
    S-->>Caller: result
"""

    assert parse_sequence_code(SEQUENCE) == expected.strip()


def test_parse_sequence_returns_none_when_section_is_missing():
    text = """\
# Task

## Goal

Implement checkout.

# Gherkins
"""

    assert parse_sequence_language(text) is None
    assert parse_sequence_code(text) is None


def test_parse_sequence_stops_at_next_top_level_heading():
    text = """\
# Sequence

```mermaid
sequenceDiagram
```

# Gherkins

```gherkin
Given a checkout service
```
"""

    assert parse_sequence_code(text) == "sequenceDiagram"


def test_parse_sequence_language_strips_whitespace():
    text = """\
# Sequence

```  mermaid
sequenceDiagram
```
"""

    assert parse_sequence_language(text) == "mermaid"


def test_parse_sequence_code_supports_tilde_fence():
    text = """\
# Sequence

~~~mermaid
sequenceDiagram
    actor Caller
~~~
"""

    assert parse_sequence_language(text) == "mermaid"
    assert parse_sequence_code(text) == ("sequenceDiagram\n    actor Caller")


def test_parse_sequence_code_supports_fence_without_language():
    text = """\
# Sequence

```
sequenceDiagram
```
"""

    assert parse_sequence_code(text) == "sequenceDiagram"


def test_parse_sequence_language_raises_when_fence_is_missing():
    text = """\
# Sequence

sequenceDiagram
"""

    with pytest.raises(
        ValueError,
        match="Sequence language not found",
    ):
        parse_sequence_language(text)


def test_parse_sequence_language_raises_when_language_is_empty():
    text = """\
# Sequence

```
sequenceDiagram
```
"""

    with pytest.raises(
        ValueError,
        match="Sequence language not found",
    ):
        parse_sequence_language(text)


def test_parse_sequence_code_raises_when_fence_is_unclosed():
    text = """\
# Sequence

```mermaid
sequenceDiagram
"""

    with pytest.raises(
        ValueError,
        match="Sequence code not found",
    ):
        parse_sequence_code(text)


def test_parse_sequence_code_does_not_match_different_closing_fence():
    text = """\
# Sequence

```mermaid
sequenceDiagram
~~~
"""

    with pytest.raises(
        ValueError,
        match="Sequence code not found",
    ):
        parse_sequence_code(text)


def test_parse_sequence_supports_crlf():
    text = "# Sequence\r\n\r\n```mermaid\r\nsequenceDiagram\r\n    actor Caller\r\n```\r\n\r\n# Gherkins\r\n"

    assert parse_sequence_language(text) == "mermaid"
    assert parse_sequence_code(text) == ("sequenceDiagram\n    actor Caller")


def test_parse_sequence_code_preserves_internal_blank_lines():
    text = """\
# Sequence

```mermaid
sequenceDiagram

    actor Caller

    Caller->>S: checkout()
```
"""

    assert parse_sequence_code(text) == ("sequenceDiagram\n\n    actor Caller\n\n    Caller->>S: checkout()")


def test_parse_sequence_does_not_match_bold_heading():
    text = """\
**# Sequence**

```mermaid
sequenceDiagram
```
"""

    assert parse_sequence_language(text) is None
    assert parse_sequence_code(text) is None


def test_parse_sequence_code_returns_empty_string_for_empty_block():
    text = """\
# Sequence

```mermaid
```
"""

    assert parse_sequence_code(text) == ""
