import ast

import pytest

from internal.parsers.participant import (
    parse_participant_description,
    parse_participant_fqn,
    parse_participant_interface_code,
    parse_participant_interface_language,
    parse_participant_returns,
    parse_participant_steps,
    parse_participant_type,
    parse_participants,
)

PARTICIPANT = '''\
## CheckoutService

### FQN

services.checkout::CheckoutService

### Role

Service

### Interface

```python
class CheckoutService:
    """Description:
    Processes checkout requests and persists orders.
    """

    def checkout(self, cart):
        """Steps:
        - Validate the cart.
        - Create the order.
        - Persist the order.

        Returns:
        The created order.
        """
        ...
```
'''

TASK = f'''\
# Task

## ID

004_checkout_service

# Participants

{PARTICIPANT}
## OrderRepository

### FQN

services.orders::OrderRepository

### Role

Repository

### Interface

```python
class OrderRepository:
    """Description:
    Stores orders.
    """

    def save(self, order):
        """Steps:
        - Save the order.

        Returns:
        The saved order.
        """
        ...
```
'''

CRLF_PARTICIPANT = PARTICIPANT.replace("\n", "\r\n")


def test_parse_participants():
    participants = parse_participants(TASK)

    assert len(participants) == 2
    assert participants[0].startswith("## CheckoutService")
    assert participants[1].startswith("## OrderRepository")


def test_parse_participants_preserves_participant_content():
    participants = parse_participants(TASK)

    assert "services.checkout::CheckoutService" in participants[0]
    assert "Processes checkout requests" in participants[0]
    assert "services.orders::OrderRepository" in participants[1]


def test_parse_participants_returns_empty_list_when_section_is_missing():
    assert parse_participants("# Task\n\nNo participants.") == []


def test_parse_participants_returns_empty_list_when_section_is_empty():
    text = """\
# Task

# Participants

# Sequence
"""

    assert parse_participants(text) == []


def test_parse_participants_does_not_match_nested_headings():
    text = """\
# Participants

### NotAParticipant

#### AlsoNotAParticipant

## CheckoutService

### FQN

services.checkout::CheckoutService
"""

    participants = parse_participants(text)

    assert len(participants) == 1
    assert participants[0].startswith("## CheckoutService")


def test_parse_participants_stops_at_next_level_one_heading():
    text = """\
# Participants

## CheckoutService

### FQN

services.checkout::CheckoutService

# Sequence

## NotAParticipant
"""

    participants = parse_participants(text)

    assert len(participants) == 1
    assert "NotAParticipant" not in participants[0]


def test_parse_participants_supports_crlf():
    participants = parse_participants(TASK.replace("\n", "\r\n"))

    assert len(participants) == 2
    assert participants[0].startswith("## CheckoutService")
    assert participants[1].startswith("## OrderRepository")


def test_parse_participants_does_not_support_bold_headings():
    text = TASK.replace("# Participants", "**# Participants**")

    assert parse_participants(text) == []


def test_parse_participant_fqn():
    assert parse_participant_fqn(PARTICIPANT) == ("services.checkout::CheckoutService")


def test_parse_participant_fqn_ignores_empty_lines():
    text = """\
### FQN


    services.checkout::CheckoutService
"""

    assert parse_participant_fqn(text) == ("services.checkout::CheckoutService")


def test_parse_participant_fqn_raises_when_missing():
    with pytest.raises(ValueError, match="Participant FQN not found"):
        parse_participant_fqn("## CheckoutService")


def test_parse_participant_type():
    assert parse_participant_type(PARTICIPANT) == "Service"


def test_parse_participant_type_raises_when_missing():
    with pytest.raises(ValueError, match="Participant role not found"):
        parse_participant_type("## CheckoutService")


def test_parse_participant_description():
    assert parse_participant_description(PARTICIPANT) == ("Processes checkout requests and persists orders.")


def test_parse_participant_description_raises_when_missing():
    text = """\
### Interface

```python
class CheckoutService:
    pass
```
"""

    with pytest.raises(
        ValueError,
        match="Participant description not found",
    ):
        parse_participant_description(text)


def test_parse_participant_description_ignores_function_docstrings():
    text = '''\
### Interface

```python
class CheckoutService:
    """Class without a description."""

    def checkout(self):
        """Description:
        This is a method description.
        """
        ...
```
'''

    with pytest.raises(
        ValueError,
        match="Participant description not found",
    ):
        parse_participant_description(text)


def test_parse_participant_steps():
    assert parse_participant_steps(PARTICIPANT) == [
        "Validate the cart.",
        "Create the order.",
        "Persist the order.",
    ]


def test_parse_participant_steps_collects_steps_from_multiple_methods():
    text = '''\
### Interface

```python
class CheckoutService:
    def validate(self):
        """Steps:
        - Validate the cart.
        """

    async def checkout(self):
        """Steps:
        - Create the order.
        - Persist the order.
        """
```
'''

    assert parse_participant_steps(text) == [
        "Validate the cart.",
        "Create the order.",
        "Persist the order.",
    ]


def test_parse_participant_steps_returns_empty_list_when_missing():
    text = """\
### Interface

```python
class CheckoutService:
    def checkout(self):
        pass
```
"""

    assert parse_participant_steps(text) == []


def test_parse_participant_steps_ignores_empty_steps_section():
    text = '''\
### Interface

```python
class CheckoutService:
    def checkout(self):
        """Steps:

        Returns:
        The created order.
        """
```
'''

    assert parse_participant_steps(text) == []


def test_parse_participant_returns():
    assert parse_participant_returns(PARTICIPANT) == "The created order."


def test_parse_participant_returns_collects_returns_from_multiple_methods():
    text = '''\
### Interface

```python
class CheckoutService:
    def validate(self):
        """Returns:
        Validation result.
        """

    async def checkout(self):
        """Returns:
        The created order.
        """
```
'''

    assert parse_participant_returns(text) == ("Validation result.\nThe created order.")


def test_parse_participant_returns_returns_none_when_missing():
    text = """\
### Interface

```python
class CheckoutService:
    def checkout(self):
        pass
```
"""

    assert parse_participant_returns(text) is None


def test_parse_participant_returns_ignores_empty_returns_sections():
    text = '''\
### Interface

```python
class CheckoutService:
    def checkout(self):
        """Returns:

        """
```
'''

    assert parse_participant_returns(text) is None


def test_parse_participant_interface_language():
    assert parse_participant_interface_language(PARTICIPANT) == "python"


def test_parse_participant_interface_language_supports_tilde_fence():
    text = """\
### Interface

~~~python
class CheckoutService:
    pass
~~~
"""

    assert parse_participant_interface_language(text) == "python"


def test_parse_participant_interface_language_raises_when_missing():
    with pytest.raises(
        ValueError,
        match="Participant interface language not found",
    ):
        parse_participant_interface_language("## CheckoutService")


def test_parse_participant_interface_language_raises_when_empty():
    text = """\
### Interface

```
class CheckoutService:
    pass
```
"""

    with pytest.raises(
        ValueError,
        match="Participant interface language not found",
    ):
        parse_participant_interface_language(text)


def test_parse_participant_interface_code():
    import re

    match = re.search(
        r"^### Interface[ \t]*\r?\n"
        r"(?:[ \t]*\r?\n)*"
        r"[ \t]*(```|~~~)[^\r\n]*\r?\n"
        r"(.*?)^[ \t]*\1[ \t]*\r?$",
        PARTICIPANT,
        re.MULTILINE | re.DOTALL,
    )

    assert match is not None
    assert parse_participant_interface_code(PARTICIPANT) == (match.group(2).strip().replace("\r\n", "\n"))


@pytest.mark.parametrize("fence", ["```", "~~~"])
def test_parse_participant_interface_code_supports_fence_types(fence):
    text = f"""\
### Interface

{fence}python
class CheckoutService:
    pass
{fence}
"""

    assert parse_participant_interface_code(text) == ("class CheckoutService:\n    pass")


def test_parse_participant_interface_code_supports_crlf():
    assert parse_participant_interface_code(CRLF_PARTICIPANT) == (parse_participant_interface_code(PARTICIPANT))


def test_parse_participant_interface_code_raises_when_missing():
    with pytest.raises(
        ValueError,
        match="Participant interface code not found",
    ):
        parse_participant_interface_code("## CheckoutService")


@pytest.mark.parametrize(
    "text",
    [
        "",
        "### Interface\n\nNo code block.",
        "### Interface\n\n```python\nclass CheckoutService:\n    pass\n",
        "### Interface\n\n~~~python\nclass CheckoutService:\n    pass\n```",
        "### Interface\n\n```\nclass CheckoutService:\n    pass\n```",
    ],
)
def test_parse_participant_interface_code_rejects_invalid_blocks(text):
    with pytest.raises(
        ValueError,
        match="Participant interface code not found",
    ):
        parse_participant_interface_code(text)


def test_parse_participant_interface_code_returns_valid_python():
    code = parse_participant_interface_code(PARTICIPANT)

    assert isinstance(ast.parse(code), ast.Module)


def test_parse_participant_description_propagates_syntax_error():
    text = """\
### Interface

```python
class CheckoutService(
```
"""

    with pytest.raises(SyntaxError):
        parse_participant_description(text)
