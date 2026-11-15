from __future__ import annotations

import pytest

from internal.parsers.task import TaskParser


@pytest.fixture
def parser() -> TaskParser:
    return TaskParser()


def make_task(
    *,
    goal: str = "Implement checkout service.",
    participants: str | None = None,
    sequence: str = "sequenceDiagram\n    A->>B: Request",
    gherkins: str | None = None,
) -> str:
    if participants is None:
        participants = """\
## FQN
app.services.CheckoutService
## Role
Validates and processes checkout requests.
## Interface
```python
async def checkout(order_id: str) -> dict:
    ...
```
"""

    if gherkins is None:
        gherkins = """\
## Scenario: Successful checkout
### FQNs
- app.services.CheckoutService
### Gherkin
```gherkin
Given a valid order
When checkout is requested
Then the order is completed
And the result is returned
```
"""

    return f"""\
# Goal
{goal}

# Participants
{participants}
# Sequence
```mermaid
{sequence}
```

# Gherkins
{gherkins}
"""


def test_parse_returns_all_sections(parser: TaskParser) -> None:
    result = parser.parse(make_task())

    assert result == {
        "goal": "Implement checkout service.",
        "participants": [
            {
                "fqn": "app.services.CheckoutService",
                "role": "Validates and processes checkout requests.",
                "interface": "async def checkout(order_id: str) -> dict:\n    ...",
            },
        ],
        "sequence": "sequenceDiagram\n    A->>B: Request",
        "gherkins": [
            {
                "name": "Successful checkout",
                "fqns": ["app.services.CheckoutService"],
                "gherkin": {
                    "given": ["a valid order"],
                    "when": ["checkout is requested"],
                    "then": [
                        "the order is completed",
                        "the result is returned",
                    ],
                },
            },
        ],
    }


def test_parse_strips_goal_whitespace(parser: TaskParser) -> None:
    result = parser.parse(make_task(goal="  Implement checkout service.  "))

    assert result["goal"] == "Implement checkout service."


def test_parse_preserves_sequence_content(parser: TaskParser) -> None:
    sequence = """\
sequenceDiagram
    Client->>Service: Request
    Service-->>Client: Response"""

    result = parser.parse(make_task(sequence=sequence))

    assert result["sequence"] == sequence


def test_parse_preserves_participant_interface(parser: TaskParser) -> None:
    interface = """\
class CheckoutService:
    async def checkout(self, order_id: str) -> dict:
        ..."""

    participants = f"""\
## FQN
app.services.CheckoutService
## Role
Checkout service.
## Interface
```python
{interface}
```
"""

    result = parser.parse(make_task(participants=participants))

    assert result["participants"][0]["interface"] == interface


def test_parse_parses_multiple_participants(parser: TaskParser) -> None:
    participants = """\
## FQN
app.services.CheckoutService
## Role
Processes checkout.
## Interface
```python
async def checkout() -> dict:
    ...
```

## FQN
app.repositories.OrderRepository
## Role
Persists orders.
## Interface
```python
async def save(order: dict) -> None:
    ...
```
"""

    result = parser.parse(make_task(participants=participants))

    assert result["participants"] == [
        {
            "fqn": "app.services.CheckoutService",
            "role": "Processes checkout.",
            "interface": "async def checkout() -> dict:\n    ...",
        },
        {
            "fqn": "app.repositories.OrderRepository",
            "role": "Persists orders.",
            "interface": "async def save(order: dict) -> None:\n    ...",
        },
    ]


def test_parse_strips_participant_fqn_and_role(parser: TaskParser) -> None:
    participants = """\
## FQN
    app.services.CheckoutService
## Role
    Processes checkout.
## Interface
```python
async def checkout() -> dict:
    ...
```
"""

    result = parser.parse(make_task(participants=participants))

    assert result["participants"][0]["fqn"] == "app.services.CheckoutService"
    assert result["participants"][0]["role"] == "Processes checkout."


def test_parse_parses_multiple_gherkin_scenarios(parser: TaskParser) -> None:
    gherkins = """\
## Scenario: Successful checkout
### FQNs
- app.services.CheckoutService
### Gherkin
```gherkin
Given a valid order
When checkout is requested
Then the order is completed
```

## Scenario: Invalid checkout
### FQNs
- app.services.CheckoutService
- app.repositories.OrderRepository
### Gherkin
```gherkin
Given an invalid order
When checkout is requested
Then checkout is rejected
```
"""

    result = parser.parse(make_task(gherkins=gherkins))

    assert result["gherkins"] == [
        {
            "name": "Successful checkout",
            "fqns": ["app.services.CheckoutService"],
            "gherkin": {
                "given": ["a valid order"],
                "when": ["checkout is requested"],
                "then": ["the order is completed"],
            },
        },
        {
            "name": "Invalid checkout",
            "fqns": [
                "app.services.CheckoutService",
                "app.repositories.OrderRepository",
            ],
            "gherkin": {
                "given": ["an invalid order"],
                "when": ["checkout is requested"],
                "then": ["checkout is rejected"],
            },
        },
    ]


def test_parse_parses_multiple_steps_of_same_type(parser: TaskParser) -> None:
    gherkins = """\
## Scenario: Checkout validation
### FQNs
- app.services.CheckoutService
### Gherkin
```gherkin
Given a valid customer
And a valid order
When checkout is requested
And payment is authorized
Then the order is completed
And confirmation is sent
```
"""

    result = parser.parse(make_task(gherkins=gherkins))

    assert result["gherkins"][0]["gherkin"] == {
        "given": ["a valid customer", "a valid order"],
        "when": ["checkout is requested", "payment is authorized"],
        "then": ["the order is completed", "confirmation is sent"],
    }


def test_parse_parses_fqns_without_markdown_list_prefix(
    parser: TaskParser,
) -> None:
    gherkins = """\
## Scenario: Successful checkout
### FQNs
app.services.CheckoutService
app.repositories.OrderRepository
### Gherkin
```gherkin
Given a valid order
When checkout is requested
Then the order is completed
```
"""

    result = parser.parse(make_task(gherkins=gherkins))

    assert result["gherkins"][0]["fqns"] == [
        "app.services.CheckoutService",
        "app.repositories.OrderRepository",
    ]


def test_parse_ignores_blank_gherkin_lines(parser: TaskParser) -> None:
    gherkins = """\
## Scenario: Successful checkout
### FQNs
- app.services.CheckoutService
### Gherkin
```gherkin
Given a valid order

When checkout is requested

Then the order is completed
```
"""

    result = parser.parse(make_task(gherkins=gherkins))

    assert result["gherkins"][0]["gherkin"] == {
        "given": ["a valid order"],
        "when": ["checkout is requested"],
        "then": ["the order is completed"],
    }


@pytest.mark.parametrize(
    ("text", "message"),
    [
        (
            "# Participants\n\n# Sequence\n```mermaid\nA-->B\n```\n# Gherkins\n",
            "Missing # Goal section",
        ),
        (
            "# Goal\nImplement checkout.\n# Sequence\n```mermaid\nA-->B\n```\n# Gherkins\n",
            "Missing # Goal section",
        ),
        (
            "# Goal\nImplement checkout.\n"
            "# Participants\n"
            "## FQN\napp.Service\n"
            "## Role\nService.\n"
            "## Interface\n"
            "```python\n"
            "def run(): ...\n"
            "```\n"
            "# Sequence\n"
            "# Gherkins\n",
            "Missing Mermaid sequence",
        ),
        (
            "# Goal\nImplement checkout.\n"
            "# Participants\n"
            "## FQN\napp.Service\n"
            "## Role\nService.\n"
            "## Interface\n"
            "```python\n"
            "def run(): ...\n"
            "```\n"
            "# Sequence\n"
            "```mermaid\n"
            "A-->B\n"
            "```\n",
            "Missing # Gherkins section",
        ),
    ],
)
def test_parse_raises_for_missing_sections(
    parser: TaskParser,
    text: str,
    message: str,
) -> None:
    with pytest.raises(ValueError, match=message):
        parser.parse(text)


def test_parse_raises_when_no_participants_are_found(
    parser: TaskParser,
) -> None:
    text = make_task(participants="No participant definitions.")

    with pytest.raises(ValueError, match="No participants found"):
        parser.parse(text)


def test_parse_raises_when_no_gherkin_scenarios_are_found(
    parser: TaskParser,
) -> None:
    text = make_task(gherkins="No scenarios.")

    with pytest.raises(ValueError, match="No Gherkin scenarios found"):
        parser.parse(text)


def test_parse_raises_when_and_has_no_preceding_step(
    parser: TaskParser,
) -> None:
    gherkins = """\
## Scenario: Invalid scenario
### FQNs
- app.services.CheckoutService
### Gherkin
```gherkin
And an unexpected step
```
"""

    with pytest.raises(ValueError, match="And step without a preceding step"):
        parser.parse(make_task(gherkins=gherkins))


@pytest.mark.parametrize(
    "step",
    [
        "Given",
        "When",
        "Then",
        "Unknown invalid step",
        "given lowercase step",
    ],
)
def test_parse_raises_for_invalid_gherkin_step(
    parser: TaskParser,
    step: str,
) -> None:
    gherkins = f"""\
## Scenario: Invalid scenario
### FQNs
- app.services.CheckoutService
### Gherkin
```gherkin
{step}
```
"""

    with pytest.raises(ValueError, match="Invalid Gherkin step"):
        parser.parse(make_task(gherkins=gherkins))
