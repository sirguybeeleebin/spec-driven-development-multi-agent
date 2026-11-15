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

PARTICIPANTS = """\
# Participants

## CheckoutService

### FQN

app.services.CheckoutService

### Role

service

### Interface

```python
class CheckoutService:
    \"\"\"
    Description:
    Coordinates the checkout process.
    Validates the cart and creates an order.
    \"\"\"

    async def checkout(self, cart: dict) -> dict:
        \"\"\"
        Steps:
        - Validate the cart.
        - Process the payment.
        - Create the order.

        Returns:
        The created order.
        \"\"\"
        ...

    def cancel(self, order_id: str) -> bool:
        \"\"\"
        Steps:
        - Find the order.
        - Cancel the order.

        Returns:
        True if the order was cancelled.
        \"\"\"
        ...
```

## OrderRepository

### FQN

app.repositories.OrderRepository

### Role

repository

### Interface

```python
class OrderRepository:
    \"\"\"
    Description:
    Stores and retrieves orders.
    \"\"\"

    def save(self, order: dict) -> None:
        \"\"\"
        Steps:
        - Save the order.
        \"\"\"
        ...

    def get(self, order_id: str) -> dict:
        \"\"\"
        Returns:
        The requested order.
        \"\"\"
        ...
```
"""


CHECKOUT_PARTICIPANT = PARTICIPANTS.split("## OrderRepository")[0].split("## CheckoutService")[1]


ORDER_REPOSITORY_PARTICIPANT = "## OrderRepository" + PARTICIPANTS.split("## OrderRepository")[1]


def test_parse_participants_returns_all_participants() -> None:
    result = parse_participants(PARTICIPANTS)

    assert len(result) == 2
    assert result[0].startswith("## CheckoutService")
    assert result[1].startswith("## OrderRepository")


def test_parse_participants_preserves_participant_content() -> None:
    result = parse_participants(PARTICIPANTS)

    assert "app.services.CheckoutService" in result[0]
    assert "Coordinates the checkout process." in result[0]
    assert "Validate the cart." in result[0]

    assert "app.repositories.OrderRepository" in result[1]
    assert "Stores and retrieves orders." in result[1]


def test_parse_participants_returns_empty_list_without_section() -> None:
    text = """\
# Goal

Implement checkout.

# Sequence

Checkout sequence.
"""

    assert parse_participants(text) == []


def test_parse_participants_returns_empty_list_without_participants() -> None:
    text = """\
# Participants

No participants defined.

# Sequence

Checkout sequence.
"""

    assert parse_participants(text) == []


def test_parse_participants_does_not_include_next_section() -> None:
    text = """\
# Participants

## CheckoutService

Participant description.

# Sequence

Some sequence content.
"""

    result = parse_participants(text)

    assert len(result) == 1
    assert "Participant description." in result[0]
    assert "Some sequence content." not in result[0]


def test_parse_participants_ignores_nested_headings() -> None:
    text = """\
# Participants

## CheckoutService

### FQN

app.services.CheckoutService

### Role

service

## OrderRepository

### FQN

app.repositories.OrderRepository
"""

    result = parse_participants(text)

    assert len(result) == 2
    assert "### FQN" in result[0]
    assert "### Role" in result[0]


def test_parse_participant_fqn_returns_fqn() -> None:
    assert parse_participant_fqn(CHECKOUT_PARTICIPANT) == "app.services.CheckoutService"


def test_parse_participant_fqn_strips_whitespace() -> None:
    text = """\
### FQN

    app.services.CheckoutService
"""

    assert parse_participant_fqn(text) == "app.services.CheckoutService"


def test_parse_participant_fqn_raises_without_section() -> None:
    text = """\
### Role

service
"""

    with pytest.raises(
        ValueError,
        match="Participant FQN not found",
    ):
        parse_participant_fqn(text)


def test_parse_participant_type_returns_role() -> None:
    assert parse_participant_type(CHECKOUT_PARTICIPANT) == "service"


def test_parse_participant_type_strips_whitespace() -> None:
    text = """\
### Role

    repository
"""

    assert parse_participant_type(text) == "repository"


def test_parse_participant_type_raises_without_section() -> None:
    text = """\
### FQN

app.services.CheckoutService
"""

    with pytest.raises(
        ValueError,
        match="Participant role not found",
    ):
        parse_participant_type(text)


def test_parse_participant_description_returns_class_description() -> None:
    result = parse_participant_description(CHECKOUT_PARTICIPANT)

    assert result == ("Coordinates the checkout process.\nValidates the cart and creates an order.")


def test_parse_participant_description_ignores_method_docstrings() -> None:
    text = """\
### Interface

```python
class CheckoutService:
    \"\"\"
    Description:
    Class description.
    \"\"\"

    def checkout(self):
        \"\"\"
        Description:
        Method description.
        \"\"\"
        ...
```
"""

    assert parse_participant_description(text) == "Class description."


def test_parse_participant_description_supports_multiline_description() -> None:
    text = """\
### Interface

```python
class CheckoutService:
    \"\"\"
    Description:
    First line.

    Second line.
    Third line.
    \"\"\"
```
"""

    assert parse_participant_description(text) == ("First line.\n\nSecond line.\nThird line.")


def test_parse_participant_description_raises_without_description() -> None:
    text = """\
### Interface

```python
class CheckoutService:
    \"\"\"
    Class without description.
    \"\"\"
```
"""

    with pytest.raises(
        ValueError,
        match="Participant description not found",
    ):
        parse_participant_description(text)


def test_parse_participant_description_raises_without_class() -> None:
    text = """\
### Interface

```python
def checkout():
    \"\"\"
    Description:
    Function description.
    \"\"\"
```
"""

    with pytest.raises(
        ValueError,
        match="Participant description not found",
    ):
        parse_participant_description(text)


def test_parse_participant_description_raises_for_invalid_python() -> None:
    text = """\
### Interface

```python
class CheckoutService
    invalid syntax
```
"""

    with pytest.raises(SyntaxError):
        parse_participant_description(text)


def test_parse_participant_steps_returns_all_method_steps() -> None:
    result = parse_participant_steps(CHECKOUT_PARTICIPANT)

    assert result == [
        "Validate the cart.",
        "Process the payment.",
        "Create the order.",
        "Find the order.",
        "Cancel the order.",
    ]


def test_parse_participant_steps_returns_empty_list_without_steps() -> None:
    text = """\
### Interface

```python
class CheckoutService:
    def checkout(self):
        \"\"\"
        Returns:
        The created order.
        \"\"\"
        ...
```
"""

    assert parse_participant_steps(text) == []


def test_parse_participant_steps_ignores_methods_without_docstrings() -> None:
    text = """\
### Interface

```python
class CheckoutService:
    def first(self):
        \"\"\"
        Steps:
        - First step.
        \"\"\"
        ...

    def second(self):
        ...

    def third(self):
        \"\"\"
        Steps:
        - Third step.
        \"\"\"
        ...
```
"""

    assert parse_participant_steps(text) == [
        "First step.",
        "Third step.",
    ]


def test_parse_participant_steps_ignores_docstrings_without_steps() -> None:
    text = """\
### Interface

```python
class CheckoutService:
    def first(self):
        \"\"\"
        Description:
        Method description.
        \"\"\"
        ...

    def second(self):
        \"\"\"
        Steps:
        - Second step.
        \"\"\"
        ...
```
"""

    assert parse_participant_steps(text) == ["Second step."]


def test_parse_participant_returns_combines_method_returns() -> None:
    result = parse_participant_returns(CHECKOUT_PARTICIPANT)

    assert result == ("The created order.\nTrue if the order was cancelled.")


def test_parse_participant_returns_returns_none_without_returns() -> None:
    text = """\
### Interface

```python
class CheckoutService:
    def checkout(self):
        \"\"\"
        Steps:
        - Validate the cart.
        \"\"\"
        ...
```
"""

    assert parse_participant_returns(text) is None


def test_parse_participant_returns_ignores_empty_returns() -> None:
    text = """\
### Interface

```python
class CheckoutService:
    def first(self):
        \"\"\"
        Returns:
        \"\"\"
        ...

    def second(self):
        \"\"\"
        Returns:
        A created order.
        \"\"\"
        ...
```
"""

    assert parse_participant_returns(text) == "A created order."


def test_parse_participant_returns_preserves_multiline_values() -> None:
    text = """\
### Interface

```python
class CheckoutService:
    def checkout(self):
        \"\"\"
        Returns:
        The created order.

        The order contains:
        - An identifier.
        - A creation timestamp.
        \"\"\"
        ...
```
"""

    assert parse_participant_returns(text) == (
        "The created order.\n\nThe order contains:\n- An identifier.\n- A creation timestamp."
    )


def test_parse_participant_interface_language_returns_python() -> None:
    assert parse_participant_interface_language(CHECKOUT_PARTICIPANT) == "python"


@pytest.mark.parametrize(
    "fence",
    ["```", "~~~"],
)
def test_parse_participant_interface_language_supports_fences(
    fence: str,
) -> None:
    text = f"""\
### Interface

{fence}python
class CheckoutService:
    ...
{fence}
"""

    assert parse_participant_interface_language(text) == "python"


def test_parse_participant_interface_language_returns_language_with_options() -> None:
    text = """\
### Interface

```python3 title="interface.py"
class CheckoutService:
    ...
```
"""

    assert parse_participant_interface_language(text) == 'python3 title="interface.py"'


def test_parse_participant_interface_language_raises_without_section() -> None:
    text = """\
### FQN

app.services.CheckoutService
"""

    with pytest.raises(
        ValueError,
        match="Participant interface language not found",
    ):
        parse_participant_interface_language(text)


def test_parse_participant_interface_language_raises_without_language() -> None:
    text = """\
### Interface

```
class CheckoutService:
    ...
```
"""

    with pytest.raises(
        ValueError,
        match="Participant interface language not found",
    ):
        parse_participant_interface_language(text)


def test_parse_participant_interface_code_returns_code() -> None:
    result = parse_participant_interface_code(CHECKOUT_PARTICIPANT)

    assert result.startswith("class CheckoutService:")
    assert "async def checkout" in result
    assert "def cancel" in result
    assert result.endswith("...")


@pytest.mark.parametrize(
    "fence",
    ["```", "~~~"],
)
def test_parse_participant_interface_code_supports_fences(
    fence: str,
) -> None:
    text = f"""\
### Interface

{fence}python
class CheckoutService:
    def checkout(self):
        ...
{fence}
"""

    result = parse_participant_interface_code(text)

    assert result == ("class CheckoutService:\n    def checkout(self):\n        ...")


def test_parse_participant_interface_code_strips_outer_whitespace() -> None:
    text = """\
### Interface

```python
    class CheckoutService:
        ...
```
"""

    result = parse_participant_interface_code(text)

    assert result == ("class CheckoutService:\n        ...")


def test_parse_participant_interface_code_normalizes_windows_newlines() -> None:
    text = "### Interface\r\n\r\n```python\r\nclass CheckoutService:\r\n    ...\r\n```\r\n"

    result = parse_participant_interface_code(text)

    assert "\r" not in result
    assert result == ("class CheckoutService:\n    ...")


def test_parse_participant_interface_code_raises_without_section() -> None:
    text = """\
### FQN

app.services.CheckoutService
"""

    with pytest.raises(
        ValueError,
        match="Participant interface code not found",
    ):
        parse_participant_interface_code(text)


def test_parse_participant_interface_code_raises_without_language() -> None:
    text = """\
### Interface

```
class CheckoutService:
    ...
```
"""

    with pytest.raises(
        ValueError,
        match="Participant interface code not found",
    ):
        parse_participant_interface_code(text)


def test_parse_participant_interface_code_does_not_include_content_after_fence() -> None:
    text = """\
### Interface

```python
class CheckoutService:
    ...
```

### Other

Other content.
"""

    result = parse_participant_interface_code(text)

    assert result == ("class CheckoutService:\n    ...")


def test_parse_participant_parsers_work_with_second_participant() -> None:
    assert parse_participant_fqn(ORDER_REPOSITORY_PARTICIPANT) == "app.repositories.OrderRepository"
    assert parse_participant_type(ORDER_REPOSITORY_PARTICIPANT) == "repository"
    assert parse_participant_description(ORDER_REPOSITORY_PARTICIPANT) == "Stores and retrieves orders."
    assert parse_participant_steps(ORDER_REPOSITORY_PARTICIPANT) == ["Save the order."]
    assert parse_participant_returns(ORDER_REPOSITORY_PARTICIPANT) == "The requested order."
