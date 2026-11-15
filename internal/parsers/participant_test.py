from internal.parsers.participant import (
    ParticipantDescriptionParser,
    ParticipantFQNParser,
    ParticipantInterfaceCodeParser,
    ParticipantInterfaceLanguageParser,
    ParticipantReturnsParser,
    ParticipantsParser,
    ParticipantStepsParser,
    ParticipantTypeParser,
)


def test_participants_parser_returns_all_participants():
    text = """# Participants

## UserService

### FQN

internal.services.UserService

## UserRepository

### FQN

internal.repositories.UserRepository

# Sequence
"""

    assert ParticipantsParser().parse(text) == [
        """## UserService

### FQN

internal.services.UserService""",
        """## UserRepository

### FQN

internal.repositories.UserRepository""",
    ]


def test_participants_parser_returns_empty_without_section():
    text = """# Task

## Goal

Create a user.
"""

    assert ParticipantsParser().parse(text) == []


def test_participants_parser_returns_empty_without_participants():
    text = """# Participants

Some description.

# Sequence
"""

    assert ParticipantsParser().parse(text) == []


def test_participants_parser_ignores_nested_headings():
    text = """# Participants

## UserService

### FQN

internal.services.UserService

### Role

target

#### Details

Some details.

## UserRepository

### FQN

internal.repositories.UserRepository

# Sequence
"""

    assert ParticipantsParser().parse(text) == [
        """## UserService

### FQN

internal.services.UserService

### Role

target

#### Details

Some details.""",
        """## UserRepository

### FQN

internal.repositories.UserRepository""",
    ]


def test_participants_parser_does_not_include_next_top_level_section():
    text = """# Participants

## UserService

### FQN

internal.services.UserService

# Sequence

1. UserService
"""

    assert ParticipantsParser().parse(text) == [
        """## UserService

### FQN

internal.services.UserService""",
    ]


def test_participant_fqn_parser_returns_fqn():
    text = """## UserService

### FQN

internal.services.UserService
"""

    assert ParticipantFQNParser().parse(text) == "internal.services.UserService"


def test_participant_fqn_parser_strips_whitespace():
    text = """### FQN

  internal.services.UserService
"""

    assert ParticipantFQNParser().parse(text) == "internal.services.UserService"


def test_participant_fqn_parser_raises_without_fqn():
    text = """## UserService

### Role

target
"""

    try:
        ParticipantFQNParser().parse(text)
    except ValueError as error:
        assert str(error) == "Participant FQN not found"
    else:
        raise AssertionError("ValueError was not raised")


def test_participant_type_parser_returns_role():
    text = """## UserService

### Role

target
"""

    assert ParticipantTypeParser().parse(text) == "target"


def test_participant_type_parser_strips_whitespace():
    text = """### Role

  related
"""

    assert ParticipantTypeParser().parse(text) == "related"


def test_participant_type_parser_raises_without_role():
    text = """## UserService

### FQN

internal.services.UserService
"""

    try:
        ParticipantTypeParser().parse(text)
    except ValueError as error:
        assert str(error) == "Participant role not found"
    else:
        raise AssertionError("ValueError was not raised")


def test_participant_interface_language_parser_returns_language():
    text = """### Interface

```python
class UserService:
    pass
```
"""

    assert ParticipantInterfaceLanguageParser().parse(text) == "python"


def test_participant_interface_language_parser_supports_tilde_fence():
    text = """### Interface

~~~python
class UserService:
    pass
~~~
"""

    assert ParticipantInterfaceLanguageParser().parse(text) == "python"


def test_participant_interface_language_parser_raises_without_interface():
    text = """### FQN

internal.services.UserService
"""

    try:
        ParticipantInterfaceLanguageParser().parse(text)
    except ValueError as error:
        assert str(error) == "Participant interface language not found"
    else:
        raise AssertionError("ValueError was not raised")


def test_participant_interface_language_parser_raises_without_language():
    text = """### Interface

```
class UserService:
    pass
```
"""

    try:
        ParticipantInterfaceLanguageParser().parse(text)
    except ValueError as error:
        assert str(error) == "Participant interface language not found"
    else:
        raise AssertionError("ValueError was not raised")


def test_participant_interface_code_parser_returns_code():
    text = """### Interface

```python
class UserService:
    def create(self, user: dict) -> dict:
        return user
```
"""

    assert ParticipantInterfaceCodeParser().parse(text) == (
        "class UserService:\n    def create(self, user: dict) -> dict:\n        return user"
    )


def test_participant_interface_code_parser_supports_tilde_fence():
    text = """### Interface

~~~python
class UserService:
    pass
~~~
"""

    assert ParticipantInterfaceCodeParser().parse(text) == ("class UserService:\n    pass")


def test_participant_interface_code_parser_raises_without_interface():
    text = """### FQN

internal.services.UserService
"""

    try:
        ParticipantInterfaceCodeParser().parse(text)
    except ValueError as error:
        assert str(error) == "Participant interface code not found"
    else:
        raise AssertionError("ValueError was not raised")


def test_participant_interface_code_parser_raises_without_closing_fence():
    text = """### Interface

```python
class UserService:
    pass
"""

    try:
        ParticipantInterfaceCodeParser().parse(text)
    except ValueError as error:
        assert str(error) == "Participant interface code not found"
    else:
        raise AssertionError("ValueError was not raised")


def test_participant_description_parser_returns_description():
    text = '''### Interface

```python
class UserService:
    """Description:
    Creates and manages users.

    Steps:
    - Validate user data
    - Save user

    Returns:
    A created user.
    """
    def create(self, user: dict) -> dict:
        """Steps:
        - Validate user
        - Save user

        Returns:
        Created user.
        """
        return user
```
'''

    assert ParticipantDescriptionParser().parse(text) == "Creates and manages users."


def test_participant_description_parser_returns_multiline_description():
    text = '''### Interface

```python
class UserService:
    """Description:
    Creates users.
    Updates existing users.
    Deletes users.
    """
    pass
```
'''

    assert ParticipantDescriptionParser().parse(text) == ("Creates users.\nUpdates existing users.\nDeletes users.")


def test_participant_description_parser_raises_without_class_docstring():
    text = """### Interface

```python
class UserService:
    pass
```
"""

    try:
        ParticipantDescriptionParser().parse(text)
    except ValueError as error:
        assert str(error) == "Participant description not found"
    else:
        raise AssertionError("ValueError was not raised")


def test_participant_description_parser_raises_without_description():
    text = '''### Interface

```python
class UserService:
    """User management service."""
    pass
```
'''

    try:
        ParticipantDescriptionParser().parse(text)
    except ValueError as error:
        assert str(error) == "Participant description not found"
    else:
        raise AssertionError("ValueError was not raised")


def test_participant_steps_parser_returns_steps_from_methods():
    text = '''### Interface

```python
class UserService:
    """Description:
    Creates users.
    """

    def create(self, user: dict) -> dict:
        """Steps:
        - Validate user data
        - Check email uniqueness

        Returns:
        Created user.
        """
        return user

    def delete(self, user_id: int) -> None:
        """Steps:
        - Find user
        - Delete user
        """
        pass
```
'''

    assert ParticipantStepsParser().parse(text) == [
        "Validate user data",
        "Check email uniqueness",
        "Find user",
        "Delete user",
    ]


def test_participant_steps_parser_returns_empty_without_steps():
    text = '''### Interface

```python
class UserService:
    """Description:
    Manages users.
    """

    def create(self, user: dict) -> dict:
        """Creates a user."""
        return user
```
'''

    assert ParticipantStepsParser().parse(text) == []


def test_participant_steps_parser_ignores_methods_without_docstrings():
    text = '''### Interface

```python
class UserService:
    """Description:
    Manages users.
    """

    def create(self, user: dict) -> dict:
        """Steps:
        - Validate user
        """
        return user

    def delete(self, user_id: int) -> None:
        pass
```
'''

    assert ParticipantStepsParser().parse(text) == ["Validate user"]


def test_participant_steps_parser_returns_steps_from_async_methods():
    text = '''### Interface

```python
class UserService:
    """Description:
    Manages users.
    """

    async def create(self, user: dict) -> dict:
        """Steps:
        - Validate user
        - Save user
        """
        return user
```
'''

    assert ParticipantStepsParser().parse(text) == [
        "Validate user",
        "Save user",
    ]


def test_participant_returns_parser_returns_method_returns():
    text = '''### Interface

```python
class UserService:
    """Description:
    Manages users.
    """

    def create(self, user: dict) -> dict:
        """Steps:
        - Validate user

        Returns:
        Created user.
        """
        return user

    def get(self, user_id: int) -> dict:
        """Returns:
        Found user.
        """
        return {}
```
'''

    assert ParticipantReturnsParser().parse(text) == ("Created user.\nFound user.")


def test_participant_returns_parser_returns_multiline_returns():
    text = '''### Interface

```python
class UserService:
    """Description:
    Manages users.
    """

    def create(self, user: dict) -> dict:
        """Returns:
        Created user.
        The returned user contains an identifier.
        """
        return user
```
'''

    assert ParticipantReturnsParser().parse(text) == ("Created user.\nThe returned user contains an identifier.")


def test_participant_returns_parser_returns_none_without_returns():
    text = '''### Interface

```python
class UserService:
    """Description:
    Manages users.
    """

    def create(self, user: dict) -> dict:
        """Steps:
        - Validate user
        """
        return user
```
'''

    assert ParticipantReturnsParser().parse(text) is None


def test_participant_returns_parser_ignores_empty_returns():
    text = '''### Interface

```python
class UserService:
    """Description:
    Manages users.
    """

    def create(self, user: dict) -> dict:
        """Returns:

        Steps:
        - Validate user
        """
        return user
```
'''

    assert ParticipantReturnsParser().parse(text) is None


def test_participant_returns_parser_supports_async_methods():
    text = '''### Interface

```python
class UserService:
    """Description:
    Manages users.
    """

    async def create(self, user: dict) -> dict:
        """Returns:
        Created user.
        """
        return user
```
'''

    assert ParticipantReturnsParser().parse(text) == "Created user."
