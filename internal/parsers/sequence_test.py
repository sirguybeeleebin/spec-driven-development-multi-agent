from internal.parsers.sequence import SequenceCodeParser, SequenceLanguageParser


def test_sequence_language_parser_returns_language():
    text = """# Sequence

```mermaid
flowchart TD
    A --> B
```
"""

    assert SequenceLanguageParser().parse(text) == "mermaid"


def test_sequence_language_parser_supports_tilde_fence():
    text = """# Sequence

~~~python
print("hello")
~~~
"""

    assert SequenceLanguageParser().parse(text) == "python"


def test_sequence_language_parser_strips_whitespace():
    text = """# Sequence

```mermaid
flowchart TD
    A --> B
```
"""

    assert SequenceLanguageParser().parse(text) == "mermaid"


def test_sequence_language_parser_returns_none_without_section():
    text = """# Task

## Goal

Create a user.
"""

    assert SequenceLanguageParser().parse(text) is None


def test_sequence_language_parser_raises_without_code_fence():
    text = """# Sequence

flowchart TD
    A --> B
"""

    try:
        SequenceLanguageParser().parse(text)
    except ValueError as error:
        assert str(error) == "Sequence language not found"
    else:
        raise AssertionError("ValueError was not raised")


def test_sequence_language_parser_raises_without_language():
    text = """# Sequence

```
flowchart TD
    A --> B
```
"""

    try:
        SequenceLanguageParser().parse(text)
    except ValueError as error:
        assert str(error) == "Sequence language not found"
    else:
        raise AssertionError("ValueError was not raised")


def test_sequence_language_parser_ignores_code_fence_in_another_section():
    text = """# Task

```python
print("hello")
```

# Sequence

No code fence here.
"""

    try:
        SequenceLanguageParser().parse(text)
    except ValueError as error:
        assert str(error) == "Sequence language not found"
    else:
        raise AssertionError("ValueError was not raised")


def test_sequence_language_parser_does_not_include_next_section():
    text = """# Sequence

```mermaid
flowchart TD
    A --> B
```

# Gherkins

```gherkin
Given user exists
```
"""

    assert SequenceLanguageParser().parse(text) == "mermaid"


def test_sequence_code_parser_returns_code():
    text = """# Sequence

```mermaid
flowchart TD
    A --> B
    B --> C
```
"""

    assert SequenceCodeParser().parse(text) == ("flowchart TD\n    A --> B\n    B --> C")


def test_sequence_code_parser_supports_tilde_fence():
    text = """# Sequence

~~~python
def create_user():
    return {"id": 1}
~~~
"""

    assert SequenceCodeParser().parse(text) == ('def create_user():\n    return {"id": 1}')


def test_sequence_code_parser_preserves_internal_indentation():
    text = """# Sequence

```mermaid
    flowchart TD
        A --> B
```
"""

    assert SequenceCodeParser().parse(text) == ("flowchart TD\n        A --> B")


def test_sequence_code_parser_returns_none_without_section():
    text = """# Task

## Goal

Create a user.
"""

    assert SequenceCodeParser().parse(text) is None


def test_sequence_code_parser_raises_without_code_fence():
    text = """# Sequence

flowchart TD
    A --> B
"""

    try:
        SequenceCodeParser().parse(text)
    except ValueError as error:
        assert str(error) == "Sequence code not found"
    else:
        raise AssertionError("ValueError was not raised")


def test_sequence_code_parser_raises_without_closing_fence():
    text = """# Sequence

```mermaid
flowchart TD
    A --> B
"""

    try:
        SequenceCodeParser().parse(text)
    except ValueError as error:
        assert str(error) == "Sequence code not found"
    else:
        raise AssertionError("ValueError was not raised")


def test_sequence_code_parser_requires_matching_fence():
    text = """# Sequence

```mermaid
flowchart TD
    A --> B
~~~
"""

    try:
        SequenceCodeParser().parse(text)
    except ValueError as error:
        assert str(error) == "Sequence code not found"
    else:
        raise AssertionError("ValueError was not raised")


def test_sequence_code_parser_does_not_include_next_section():
    text = """# Sequence

```mermaid
flowchart TD
    A --> B
```

# Gherkins

```gherkin
Given user exists
```
"""

    assert SequenceCodeParser().parse(text) == ("flowchart TD\n    A --> B")


def test_sequence_code_parser_returns_empty_code_for_empty_fence():
    text = """# Sequence

```mermaid
```
"""

    assert SequenceCodeParser().parse(text) == ""
