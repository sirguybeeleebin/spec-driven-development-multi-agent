import pytest

from internal.parsers.gherkin import (
    parse_gherkin_fqns,
    parse_gherkin_given,
    parse_gherkin_scenario,
    parse_gherkin_scenarios,
    parse_gherkin_then,
    parse_gherkin_when,
)

SCENARIO = """\
## Scenario: checkout persists order and lines

### FQNs

- services.checkout::CheckoutService
- services.orders::OrderRepository

### Gherkin

```gherkin
Given a valid cart
And the customer exists
When checkout is requested
And the order is saved
Then the order is persisted
And the order lines are persisted
```
"""

TASK = f"""\
# Task

## ID

004_checkout_service

# Gherkins

{SCENARIO}
## Scenario: empty lines raises CheckoutValidationError

### FQNs

- services.checkout::CheckoutService

### Gherkin

```gherkin
Given an empty cart
When checkout is requested
Then CheckoutValidationError is raised
```
"""

CRLF_TASK = TASK.replace("\n", "\r\n")


@pytest.mark.parametrize("text", [TASK, CRLF_TASK])
def test_parse_gherkin_scenarios(text):
    scenarios = parse_gherkin_scenarios(text)

    assert len(scenarios) == 2
    assert "Scenario: checkout persists order and lines" in scenarios[0]
    assert "Scenario: empty lines raises CheckoutValidationError" in scenarios[1]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (
            "## Scenario: checkout persists order and lines",
            "checkout persists order and lines",
        ),
        (
            "text without a scenario",
            "",
        ),
    ],
)
def test_parse_gherkin_scenario(text, expected):
    assert parse_gherkin_scenario(text) == expected


def test_parse_gherkin_fqns():
    assert parse_gherkin_fqns(SCENARIO) == [
        "services.checkout::CheckoutService",
        "services.orders::OrderRepository",
    ]


def test_parse_gherkin_fqns_removes_backticks():
    text = """\
### FQNs

- `services.checkout::CheckoutService`
- `services.orders::OrderRepository`

### Gherkin
"""

    assert parse_gherkin_fqns(text) == [
        "services.checkout::CheckoutService",
        "services.orders::OrderRepository",
    ]


def test_parse_gherkin_given():
    assert parse_gherkin_given(SCENARIO) == [
        "a valid cart",
        "the customer exists",
    ]


def test_parse_gherkin_when():
    assert parse_gherkin_when(SCENARIO) == [
        "checkout is requested",
        "the order is saved",
    ]


def test_parse_gherkin_then():
    assert parse_gherkin_then(SCENARIO) == [
        "the order is persisted",
        "the order lines are persisted",
    ]


def test_parse_gherkin_given_stops_before_when():
    text = """\
### Gherkin

```gherkin
Given the cart exists
When checkout is requested
And the order is saved
Then the order is persisted
```
"""

    assert parse_gherkin_given(text) == ["the cart exists"]


def test_parse_gherkin_when_stops_before_then():
    text = """\
### Gherkin

```gherkin
Given the cart exists
When checkout is requested
And the order is saved
Then the order is persisted
And the response is returned
```
"""

    assert parse_gherkin_when(text) == [
        "checkout is requested",
        "the order is saved",
    ]


def test_parse_gherkin_then_ignores_steps_before_then():
    text = """\
### Gherkin

```gherkin
Given the cart exists
And the customer exists
When checkout is requested
And the order is saved
Then the order is persisted
And the response is returned
```
"""

    assert parse_gherkin_then(text) == [
        "the order is persisted",
        "the response is returned",
    ]


@pytest.mark.parametrize("fence", ["```", "~~~"])
def test_parse_gherkin_supports_fence_types(fence):
    text = f"""\
### Gherkin

{fence}gherkin
Given the cart exists
When checkout is requested
Then the order is persisted
{fence}
"""

    assert parse_gherkin_given(text) == ["the cart exists"]
    assert parse_gherkin_when(text) == ["checkout is requested"]
    assert parse_gherkin_then(text) == ["the order is persisted"]


def test_parse_gherkin_supports_crlf():
    assert parse_gherkin_given(CRLF_TASK) == [
        "a valid cart",
        "the customer exists",
    ]
    assert parse_gherkin_when(CRLF_TASK) == [
        "checkout is requested",
        "the order is saved",
    ]
    assert parse_gherkin_then(CRLF_TASK) == [
        "the order is persisted",
        "the order lines are persisted",
    ]


@pytest.mark.parametrize(
    "parser",
    [
        parse_gherkin_scenarios,
        parse_gherkin_fqns,
        parse_gherkin_given,
        parse_gherkin_when,
        parse_gherkin_then,
    ],
)
def test_parsers_return_empty_list_when_section_is_missing(parser):
    assert parser("# Task\n\nNo Gherkin content.") == []


def test_parse_gherkin_scenario_returns_empty_string_when_missing():
    assert parse_gherkin_scenario("# Task\n\nNo scenario.") == ""


@pytest.mark.parametrize(
    "text",
    [
        "",
        "### Gherkin\n\nNo code block.",
        "### Gherkin\n\n```gherkin\nGiven the cart exists\n",
    ],
)
def test_parse_gherkin_steps_return_empty_lists_without_closed_code_block(text):
    assert parse_gherkin_given(text) == []
    assert parse_gherkin_when(text) == []
    assert parse_gherkin_then(text) == []


def test_parse_gherkin_ignores_non_step_lines():
    text = """\
### Gherkin

```gherkin
Feature: Checkout

Given the cart exists
Some explanatory text
When checkout is requested
Some other text
Then the order is persisted
```
"""

    assert parse_gherkin_given(text) == ["the cart exists"]
    assert parse_gherkin_when(text) == ["checkout is requested"]
    assert parse_gherkin_then(text) == ["the order is persisted"]
