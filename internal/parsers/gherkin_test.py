import pytest

from internal.parsers.gherkin import (
    parse_gherkin_fqns,
    parse_gherkin_given,
    parse_gherkin_scenario,
    parse_gherkin_scenarios,
    parse_gherkin_then,
    parse_gherkin_when,
)

GHERKIN = """\
# Gherkins

## Scenario: *User successfully checks out*

### FQNs

- `app.services.CheckoutService`
- `app.repositories.OrderRepository`

### Gherkin

```gherkin
Given the user has items in the cart
And the user is authenticated
When the user submits the checkout request
And the payment is confirmed
Then an order is created
And the cart is cleared
```

## Scenario: *Checkout fails*

### FQNs

- `app.services.CheckoutService`

### Gherkin

```gherkin
Given the cart is empty
When the user submits the checkout request
Then the checkout fails
```
"""


def test_parse_gherkin_scenarios_returns_all_scenarios() -> None:
    scenarios = parse_gherkin_scenarios(GHERKIN)

    assert len(scenarios) == 2
    assert "User successfully checks out" in scenarios[0]
    assert "Checkout fails" in scenarios[1]


def test_parse_gherkin_scenarios_preserves_scenario_content() -> None:
    scenarios = parse_gherkin_scenarios(GHERKIN)

    assert "app.services.CheckoutService" in scenarios[0]
    assert "Given the user has items in the cart" in scenarios[0]
    assert "Then an order is created" in scenarios[0]


def test_parse_gherkin_scenarios_returns_empty_list_without_section() -> None:
    text = """\
# Goal

Implement checkout.

# Participants

- CheckoutService
"""

    assert parse_gherkin_scenarios(text) == []


def test_parse_gherkin_scenarios_returns_empty_list_without_scenarios() -> None:
    text = """\
# Gherkins

Some description without scenarios.

# Other section

Other content.
"""

    assert parse_gherkin_scenarios(text) == []


def test_parse_gherkin_scenario_returns_scenario_name() -> None:
    text = "## Scenario: *User successfully checks out*"

    assert parse_gherkin_scenario(text) == "User successfully checks out"


def test_parse_gherkin_scenario_strips_whitespace() -> None:
    text = "## Scenario: *  Checkout fails  *"

    assert parse_gherkin_scenario(text) == "Checkout fails"


def test_parse_gherkin_scenario_returns_empty_string_without_heading() -> None:
    text = """\
### FQNs

- `app.services.CheckoutService`
"""

    assert parse_gherkin_scenario(text) == ""


def test_parse_gherkin_fqns_returns_all_fqns() -> None:
    result = parse_gherkin_fqns(GHERKIN.split("## Scenario: *Checkout fails*")[0])

    assert result == [
        "app.services.CheckoutService",
        "app.repositories.OrderRepository",
    ]


def test_parse_gherkin_fqns_strips_backticks_and_whitespace() -> None:
    text = """\
### FQNs

- `app.services.CheckoutService`
-   `app.repositories.OrderRepository`
"""

    assert parse_gherkin_fqns(text) == [
        "app.services.CheckoutService",
        "app.repositories.OrderRepository",
    ]


def test_parse_gherkin_fqns_returns_empty_list_without_section() -> None:
    text = """\
### Participants

- `app.services.CheckoutService`
"""

    assert parse_gherkin_fqns(text) == []


def test_parse_gherkin_given_returns_given_and_and_steps() -> None:
    assert parse_gherkin_given(GHERKIN.split("## Scenario: *Checkout fails*")[0]) == [
        "the user has items in the cart",
        "the user is authenticated",
    ]


def test_parse_gherkin_given_stops_before_when() -> None:
    text = """\
### Gherkin

```gherkin
Given the cart contains an item
And the user is authenticated
When the user submits checkout
And the payment is confirmed
Then the order is created
```
"""

    assert parse_gherkin_given(text) == [
        "the cart contains an item",
        "the user is authenticated",
    ]


def test_parse_gherkin_given_returns_empty_list_without_given_steps() -> None:
    text = """\
### Gherkin

```gherkin
When the user submits checkout
Then the order is created
```
"""

    assert parse_gherkin_given(text) == []


def test_parse_gherkin_when_returns_when_and_and_steps() -> None:
    assert parse_gherkin_when(GHERKIN.split("## Scenario: *Checkout fails*")[0]) == [
        "the user submits the checkout request",
        "the payment is confirmed",
    ]


def test_parse_gherkin_when_ignores_and_before_when() -> None:
    text = """\
### Gherkin

```gherkin
Given the cart contains an item
And the user is authenticated
When the user submits checkout
And the payment is confirmed
Then the order is created
```
"""

    assert parse_gherkin_when(text) == [
        "the user submits checkout",
        "the payment is confirmed",
    ]


def test_parse_gherkin_when_stops_before_then() -> None:
    text = """\
### Gherkin

```gherkin
When the user submits checkout
And the payment is confirmed
Then the order is created
And the cart is cleared
```
"""

    assert parse_gherkin_when(text) == [
        "the user submits checkout",
        "the payment is confirmed",
    ]


def test_parse_gherkin_when_returns_empty_list_without_when_steps() -> None:
    text = """\
### Gherkin

```gherkin
Given the cart contains an item
Then the order is created
```
"""

    assert parse_gherkin_when(text) == []


def test_parse_gherkin_then_returns_then_and_and_steps() -> None:
    assert parse_gherkin_then(GHERKIN.split("## Scenario: *Checkout fails*")[0]) == [
        "an order is created",
        "the cart is cleared",
    ]


def test_parse_gherkin_then_ignores_and_before_then() -> None:
    text = """\
### Gherkin

```gherkin
Given the cart contains an item
And the user is authenticated
When the user submits checkout
And the payment is confirmed
Then the order is created
And the cart is cleared
```
"""

    assert parse_gherkin_then(text) == [
        "the order is created",
        "the cart is cleared",
    ]


def test_parse_gherkin_then_returns_empty_list_without_then_steps() -> None:
    text = """\
### Gherkin

```gherkin
Given the cart contains an item
When the user submits checkout
```
"""

    assert parse_gherkin_then(text) == []


@pytest.mark.parametrize(
    "fence",
    ["```", "~~~"],
)
def test_parse_gherkin_steps_support_both_fence_styles(
    fence: str,
) -> None:
    text = f"""\
### Gherkin

{fence}gherkin
Given the cart contains an item
When the user submits checkout
Then the order is created
{fence}
"""

    assert parse_gherkin_given(text) == [
        "the cart contains an item",
    ]
    assert parse_gherkin_when(text) == [
        "the user submits checkout",
    ]
    assert parse_gherkin_then(text) == [
        "the order is created",
    ]


def test_parse_gherkin_steps_return_empty_lists_without_gherkin_section() -> None:
    text = """\
### FQNs

- `app.services.CheckoutService`

### Description

Checkout behavior.
"""

    assert parse_gherkin_given(text) == []
    assert parse_gherkin_when(text) == []
    assert parse_gherkin_then(text) == []
