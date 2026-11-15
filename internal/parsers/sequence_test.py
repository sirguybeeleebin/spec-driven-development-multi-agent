from __future__ import annotations

import pytest

from internal.parsers.sequence import (
    parse_sequence_code,
    parse_sequence_language,
)

SEQUENCE = """\
# Goal

Implement checkout.

# Sequence

```mermaid
sequenceDiagram
    Client->>CheckoutService: checkout()
    CheckoutService-->>Client: result
```

# Gherkins

## Scenario: Successful checkout
"""


SEQUENCE_WITH_TILDE_FENCE = """\
# Sequence

~~~mermaid
sequenceDiagram
    Client->>CheckoutService: checkout()
~~~
"""


SEQUENCE_WITHOUT_LANGUAGE = """\
# Sequence

```
sequenceDiagram
    Client->>CheckoutService: checkout()
```
"""


def test_parse_sequence_language_returns_language() -> None:
    assert parse_sequence_language(SEQUENCE) == "mermaid"


def test_parse_sequence_language_supports_tilde_fence() -> None:
    assert parse_sequence_language(SEQUENCE_WITH_TILDE_FENCE) == "mermaid"


def test_parse_sequence_language_strips_whitespace() -> None:
    text = """\
# Sequence

```  mermaid
sequenceDiagram
    Client->>CheckoutService: checkout()
```
"""
    assert parse_sequence_language(text) == "mermaid"


def test_parse_sequence_language_returns_none_when_section_missing() -> None:
    text = """\
# Goal

Implement checkout.

# Gherkins

## Scenario: Successful checkout
"""
    assert parse_sequence_language(text) is None


def test_parse_sequence_language_returns_none_when_section_is_empty() -> None:
    text = """\
# Goal

Implement checkout.

# Sequence

# Gherkins
"""
    assert parse_sequence_language(text) is None


def test_parse_sequence_language_raises_when_language_is_missing() -> None:
    with pytest.raises(ValueError, match="Sequence language not found"):
        parse_sequence_language(SEQUENCE_WITHOUT_LANGUAGE)


def test_parse_sequence_language_raises_when_fence_is_missing() -> None:
    text = """\
# Sequence

sequenceDiagram
    Client->>CheckoutService: checkout()
"""
    with pytest.raises(ValueError, match="Sequence language not found"):
        parse_sequence_language(text)


def test_parse_sequence_code_returns_code() -> None:
    expected = """\
sequenceDiagram
    Client->>CheckoutService: checkout()
    CheckoutService-->>Client: result
"""
    assert parse_sequence_code(SEQUENCE) == expected.strip()


def test_parse_sequence_code_supports_tilde_fence() -> None:
    expected = """\
sequenceDiagram
    Client->>CheckoutService: checkout()
"""
    assert parse_sequence_code(SEQUENCE_WITH_TILDE_FENCE) == expected.strip()


def test_parse_sequence_code_strips_outer_whitespace() -> None:
    text = """\
# Sequence

```mermaid

sequenceDiagram
    Client->>CheckoutService: checkout()


```
"""
    expected = """\
sequenceDiagram
    Client->>CheckoutService: checkout()
"""
    assert parse_sequence_code(text) == expected.strip()


def test_parse_sequence_code_normalizes_windows_newlines() -> None:
    text = "# Sequence\r\n\r\n```mermaid\r\nsequenceDiagram\r\n    Client->>CheckoutService: checkout()\r\n```\r\n"
    expected = "sequenceDiagram\n    Client->>CheckoutService: checkout()"
    assert parse_sequence_code(text) == expected


def test_parse_sequence_code_returns_none_when_section_missing() -> None:
    text = """\
# Goal

Implement checkout.

# Gherkins

## Scenario: Successful checkout
"""
    assert parse_sequence_code(text) is None


def test_parse_sequence_code_returns_none_when_section_is_empty() -> None:
    text = """\
# Goal

Implement checkout.

# Sequence

# Gherkins
"""
    assert parse_sequence_code(text) is None


def test_parse_sequence_code_raises_when_code_fence_is_missing() -> None:
    text = """\
# Sequence

sequenceDiagram
    Client->>CheckoutService: checkout()
"""
    with pytest.raises(ValueError, match="Sequence code not found"):
        parse_sequence_code(text)


def test_parse_sequence_code_raises_when_closing_fence_is_missing() -> None:
    text = """\
# Sequence

```mermaid
sequenceDiagram
    Client->>CheckoutService: checkout()
"""
    with pytest.raises(ValueError, match="Sequence code not found"):
        parse_sequence_code(text)


def test_parse_sequence_code_does_not_include_following_section() -> None:
    text = """\
# Sequence

```mermaid
sequenceDiagram
    Client->>CheckoutService: checkout()
```

# Gherkins

## Scenario: Successful checkout
"""
    expected = """\
sequenceDiagram
    Client->>CheckoutService: checkout()
"""
    assert parse_sequence_code(text) == expected.strip()


def test_parse_sequence_code_uses_first_code_block() -> None:
    text = """\
# Sequence

```mermaid
sequenceDiagram
    Client->>CheckoutService: checkout()
```

```python
print("ignored")
```
"""
    expected = """\
sequenceDiagram
    Client->>CheckoutService: checkout()
"""
    assert parse_sequence_code(text) == expected.strip()


def test_parse_sequence_language_ignores_fence_in_another_section() -> None:
    text = """\
# Goal

```python
print("not sequence")
```

# Sequence

```mermaid
sequenceDiagram
    Client->>CheckoutService: checkout()
```
"""
    assert parse_sequence_language(text) == "mermaid"


def test_parse_sequence_code_ignores_fence_in_another_section() -> None:
    text = """\
# Goal

```python
print("not sequence")
```

# Sequence

```mermaid
sequenceDiagram
    Client->>CheckoutService: checkout()
```
"""
    expected = """\
sequenceDiagram
    Client->>CheckoutService: checkout()
"""
    assert parse_sequence_code(text) == expected.strip()
