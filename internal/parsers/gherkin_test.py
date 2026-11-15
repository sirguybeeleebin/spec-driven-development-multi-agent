from internal.parsers.gherkin import (
    GherkinFQNsParser,
    GherkinGivenParser,
    GherkinScenarioParser,
    GherkinScenariosParser,
    GherkinThenParser,
    GherkinWhenParser,
)


def test_gherkin_scenarios_parser_returns_all_scenarios():
    text = """# Gherkins

## Scenario: Create user
Given user data is valid
When user is created
Then user exists

## Scenario: Delete user
Given user exists
When user is deleted
Then user does not exist

# Other section

## Scenario: Ignored scenario
Given something
"""

    assert GherkinScenariosParser().parse(text) == [
        """## Scenario: Create user
Given user data is valid
When user is created
Then user exists""",
        """## Scenario: Delete user
Given user exists
When user is deleted
Then user does not exist""",
    ]


def test_gherkin_scenarios_parser_returns_empty_without_section():
    text = """# Task

## Goal
Create a user.
"""

    assert GherkinScenariosParser().parse(text) == []


def test_gherkin_scenarios_parser_returns_empty_without_scenarios():
    text = """# Gherkins

Some description.

# Other section
"""

    assert GherkinScenariosParser().parse(text) == []


def test_gherkin_scenarios_parser_handles_empty_section():
    text = """# Gherkins

# Other section
"""

    assert GherkinScenariosParser().parse(text) == []


def test_gherkin_scenario_parser_returns_scenario_name():
    text = """## Scenario: Create user

Given user data is valid
"""

    assert GherkinScenarioParser().parse(text) == "Create user"


def test_gherkin_scenario_parser_strips_whitespace():
    text = """## Scenario:   Create user with valid data

Given user data is valid
"""

    assert GherkinScenarioParser().parse(text) == "Create user with valid data"


def test_gherkin_scenario_parser_returns_empty_without_scenario():
    text = """# Gherkins

Some description.
"""

    assert GherkinScenarioParser().parse(text) == ""


def test_gherkin_fqns_parser_returns_all_fqns():
    text = """### FQNs

- internal.services.UserService
- `internal.repositories.UserRepository`
- internal.models.User

### Gherkin

```gherkin
Given user data is valid
```
"""

    assert GherkinFQNsParser().parse(text) == [
        "internal.services.UserService",
        "internal.repositories.UserRepository",
        "internal.models.User",
    ]


def test_gherkin_fqns_parser_ignores_non_list_lines():
    text = """### FQNs

internal.services.UserService
- internal.repositories.UserRepository
Some description

### Gherkin
"""

    assert GherkinFQNsParser().parse(text) == [
        "internal.repositories.UserRepository",
    ]


def test_gherkin_fqns_parser_returns_empty_without_section():
    text = """### Gherkin

```gherkin
Given user data is valid
```
"""

    assert GherkinFQNsParser().parse(text) == []


def test_gherkin_given_parser_returns_given_and_and_steps():
    text = """### Gherkin

```gherkin
Given user data is valid
And user email is unique
When user is created
And user is saved
Then user exists
```
"""

    assert GherkinGivenParser().parse(text) == [
        "user data is valid",
        "user email is unique",
    ]


def test_gherkin_given_parser_stops_at_when():
    text = """### Gherkin

```gherkin
Given user data is valid
When user is created
And user is saved
Then user exists
```
"""

    assert GherkinGivenParser().parse(text) == [
        "user data is valid",
    ]


def test_gherkin_given_parser_returns_empty_without_given_steps():
    text = """### Gherkin

```gherkin
When user is created
Then user exists
```
"""

    assert GherkinGivenParser().parse(text) == []


def test_gherkin_given_parser_supports_tilde_code_fence():
    text = """### Gherkin

~~~gherkin
Given user data is valid
And user email is unique
When user is created
Then user exists
~~~
"""

    assert GherkinGivenParser().parse(text) == [
        "user data is valid",
        "user email is unique",
    ]


def test_gherkin_given_parser_returns_empty_without_gherkin_section():
    text = """### FQNs

- internal.services.UserService
"""

    assert GherkinGivenParser().parse(text) == []


def test_gherkin_when_parser_returns_when_and_following_and_steps():
    text = """### Gherkin

```gherkin
Given user data is valid
And user email is unique
When user is created
And user is saved
Then user exists
And user has an identifier
```
"""

    assert GherkinWhenParser().parse(text) == [
        "user is created",
        "user is saved",
    ]


def test_gherkin_when_parser_ignores_and_before_when():
    text = """### Gherkin

```gherkin
Given user data is valid
And user email is unique
And user has a password
When user is created
Then user exists
```
"""

    assert GherkinWhenParser().parse(text) == [
        "user is created",
    ]


def test_gherkin_when_parser_returns_empty_without_when_step():
    text = """### Gherkin

```gherkin
Given user data is valid
And user email is unique
Then user exists
```
"""

    assert GherkinWhenParser().parse(text) == []


def test_gherkin_when_parser_supports_tilde_code_fence():
    text = """### Gherkin

~~~gherkin
When user is created
And user is saved
Then user exists
~~~
"""

    assert GherkinWhenParser().parse(text) == [
        "user is created",
        "user is saved",
    ]


def test_gherkin_when_parser_returns_empty_without_gherkin_section():
    text = """### FQNs

- internal.services.UserService
"""

    assert GherkinWhenParser().parse(text) == []


def test_gherkin_then_parser_returns_then_and_following_and_steps():
    text = """### Gherkin

```gherkin
Given user data is valid
When user is created
And user is saved
Then user exists
And user has an identifier
```
"""

    assert GherkinThenParser().parse(text) == [
        "user exists",
        "user has an identifier",
    ]


def test_gherkin_then_parser_ignores_and_before_then():
    text = """### Gherkin

```gherkin
Given user data is valid
When user is created
And user is saved
Then user exists
```
"""

    assert GherkinThenParser().parse(text) == [
        "user exists",
    ]


def test_gherkin_then_parser_returns_empty_without_then_step():
    text = """### Gherkin

```gherkin
Given user data is valid
When user is created
And user is saved
```
"""

    assert GherkinThenParser().parse(text) == []


def test_gherkin_then_parser_supports_tilde_code_fence():
    text = """### Gherkin

~~~gherkin
Given user data is valid
When user is created
Then user exists
And user has an identifier
~~~
"""

    assert GherkinThenParser().parse(text) == [
        "user exists",
        "user has an identifier",
    ]


def test_gherkin_then_parser_returns_empty_without_gherkin_section():
    text = """### FQNs

- internal.services.UserService
"""

    assert GherkinThenParser().parse(text) == []
