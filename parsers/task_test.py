import pytest

from parsers import TaskParser

TASK = """
# Auth Service

## Goal

Implement user authentication functionality.

## Participants

### Participant

#### FQN

`services.auth.AuthService`

#### Role

`target`

#### Interface

```python
class AuthService:
    def __init__(self, repository: UserRepository) -> None:
        self.repository = repository

    async def authenticate(self, email: str, password: str) -> User:
        '''
        Description:
            Authenticates a user using email and password.

        Steps:
            1. Find the user through UserRepository.
            2. If the user does not exist, raise AuthenticationError.
            3. Verify the submitted password.
            4. If the password is invalid, raise AuthenticationError.
            5. Return the authenticated user.
        '''
```

### Participant

#### FQN

`services.auth.UserRepository`

#### Role

`related`

#### Interface

```python
from typing import Protocol


class UserRepository(Protocol):
    async def get_by_email(self, email: str) -> User | None:
        '''
        Description:
            Finds a user by email address.

        Steps:
            1. Search for the user by email.
            2. Return the found user or None.
        '''

    async def save(self, user: User) -> None:
        '''
        Description:
            Saves a user in the repository.

        Steps:
            1. Save the provided user.
        '''
```

### Participant

#### FQN

`services.auth.AuthenticationError`

#### Role

`target`

#### Definition

```python
class AuthenticationError(Exception):
    '''
    Description:
        Error indicating that user authentication failed.
    '''
```

### Participant

#### FQN

`models.user.User`

#### Role

`related`

#### Definition

```python
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class User:
    id: str
    name: str
    email: str
    password_hash: str
```

## Diagrams

### Sequence Diagram

```mermaid
sequenceDiagram
    participant Client
    participant AuthService
    participant UserRepository

    Client->>AuthService: authenticate(email, password)
    AuthService->>UserRepository: get_by_email(email)
    UserRepository-->>AuthService: User | None

    alt User does not exist
        AuthService-->>Client: AuthenticationError
    else User exists
        AuthService->>AuthService: verify password
        alt Invalid password
            AuthService-->>Client: AuthenticationError
        else Valid password
            AuthService-->>Client: User
        end
    end
```

### Activity Diagram

```mermaid
flowchart TD
    A[Receive email and password] --> B[Find user by email]
    B --> C{User exists?}
    C -->|No| D[Raise AuthenticationError]
    C -->|Yes| E[Verify password]
    E --> F{Password valid?}
    F -->|No| D
    F -->|Yes| G[Return User]
```

## Gherkins

### Scenario: Successful authentication

#### FQN

- `services.auth.AuthService`
- `services.auth.UserRepository`
- `models.user.User`

#### Given

- a user with email "alice@example.com" exists
- the user's password hash corresponds to password "correct-password"

#### When

- the client requests authentication with email "alice@example.com"
- the client submits password "correct-password"

#### Then

- the authenticated user is returned
- the returned user's email is "alice@example.com"
- the returned user's identifier is not empty

### Scenario: Authentication with an incorrect password

#### FQN

- `services.auth.AuthService`
- `services.auth.UserRepository`
- `services.auth.AuthenticationError`
- `models.user.User`

#### Given

- a user with email "alice@example.com" exists
- the user's password hash corresponds to password "correct-password"

#### When

- the client requests authentication with email "alice@example.com"
- the client submits password "incorrect-password"

#### Then

- AuthenticationError is raised
- no authenticated user is returned

### Scenario: Authentication when the user does not exist

#### FQN

- `services.auth.AuthService`
- `services.auth.UserRepository`
- `services.auth.AuthenticationError`

#### Given

- no user with email "unknown@example.com" exists

#### When

- the client requests authentication with email "unknown@example.com"
- the client submits password "any-password"

#### Then

- AuthenticationError is raised
- no authenticated user is returned
"""


@pytest.fixture
def parsed_task() -> dict:
    return TaskParser().parse(TASK)["Auth Service"]


def test_parse_goal(parsed_task: dict) -> None:
    assert parsed_task["goal"] == ("Implement user authentication functionality.")


def test_parse_participants(parsed_task: dict) -> None:
    assert parsed_task["participants"] == [
        {
            "participant": {
                "fqn": "services.auth.AuthService",
                "role": "target",
                "interface": (
                    "class AuthService:\n"
                    "    def __init__(self, repository: UserRepository) -> None:\n"
                    "        self.repository = repository\n"
                    "\n"
                    "    async def authenticate(self, email: str, password: str) -> User:\n"
                    "        '''\n"
                    "        Description:\n"
                    "            Authenticates a user using email and password.\n"
                    "\n"
                    "        Steps:\n"
                    "            1. Find the user through UserRepository.\n"
                    "            2. If the user does not exist, raise AuthenticationError.\n"
                    "            3. Verify the submitted password.\n"
                    "            4. If the password is invalid, raise AuthenticationError.\n"
                    "            5. Return the authenticated user.\n"
                    "        '''"
                ),
            }
        },
        {
            "participant": {
                "fqn": "services.auth.UserRepository",
                "role": "related",
                "interface": (
                    "from typing import Protocol\n"
                    "\n"
                    "\n"
                    "class UserRepository(Protocol):\n"
                    "    async def get_by_email(self, email: str) -> User | None:\n"
                    "        '''\n"
                    "        Description:\n"
                    "            Finds a user by email address.\n"
                    "\n"
                    "        Steps:\n"
                    "            1. Search for the user by email.\n"
                    "            2. Return the found user or None.\n"
                    "        '''\n"
                    "\n"
                    "    async def save(self, user: User) -> None:\n"
                    "        '''\n"
                    "        Description:\n"
                    "            Saves a user in the repository.\n"
                    "\n"
                    "        Steps:\n"
                    "            1. Save the provided user.\n"
                    "        '''"
                ),
            }
        },
        {
            "participant": {
                "fqn": "services.auth.AuthenticationError",
                "role": "target",
                "definition": (
                    "class AuthenticationError(Exception):\n"
                    "    '''\n"
                    "    Description:\n"
                    "        Error indicating that user authentication failed.\n"
                    "    '''"
                ),
            }
        },
        {
            "participant": {
                "fqn": "models.user.User",
                "role": "related",
                "definition": (
                    "from dataclasses import dataclass\n"
                    "\n"
                    "\n"
                    "@dataclass(frozen=True, slots=True)\n"
                    "class User:\n"
                    "    id: str\n"
                    "    name: str\n"
                    "    email: str\n"
                    "    password_hash: str"
                ),
            }
        },
    ]


def test_parse_diagrams(parsed_task: dict) -> None:
    assert len(parsed_task["diagrams"]) == 2

    assert parsed_task["diagrams"][0] == {
        "sequence_diagram": (
            "sequenceDiagram\n"
            "    participant Client\n"
            "    participant AuthService\n"
            "    participant UserRepository\n"
            "\n"
            "    Client->>AuthService: authenticate(email, password)\n"
            "    AuthService->>UserRepository: get_by_email(email)\n"
            "    UserRepository-->>AuthService: User | None\n"
            "\n"
            "    alt User does not exist\n"
            "        AuthService-->>Client: AuthenticationError\n"
            "    else User exists\n"
            "        AuthService->>AuthService: verify password\n"
            "        alt Invalid password\n"
            "            AuthService-->>Client: AuthenticationError\n"
            "        else Valid password\n"
            "            AuthService-->>Client: User\n"
            "        end\n"
            "    end"
        )
    }

    assert parsed_task["diagrams"][1] == {
        "activity_diagram": (
            "flowchart TD\n"
            "    A[Receive email and password] --> B[Find user by email]\n"
            "    B --> C{User exists?}\n"
            "    C -->|No| D[Raise AuthenticationError]\n"
            "    C -->|Yes| E[Verify password]\n"
            "    E --> F{Password valid?}\n"
            "    F -->|No| D\n"
            "    F -->|Yes| G[Return User]"
        )
    }


def test_parse_gherkins(parsed_task: dict) -> None:
    assert parsed_task["gherkins"] == [
        {
            "scenario": "Successful authentication",
            "fqns": [
                "services.auth.AuthService",
                "services.auth.UserRepository",
                "models.user.User",
            ],
            "given": [
                'a user with email "alice@example.com" exists',
                'the user\'s password hash corresponds to password "correct-password"',
            ],
            "when": [
                'the client requests authentication with email "alice@example.com"',
                'the client submits password "correct-password"',
            ],
            "then": [
                "the authenticated user is returned",
                'the returned user\'s email is "alice@example.com"',
                "the returned user's identifier is not empty",
            ],
        },
        {
            "scenario": "Authentication with an incorrect password",
            "fqns": [
                "services.auth.AuthService",
                "services.auth.UserRepository",
                "services.auth.AuthenticationError",
                "models.user.User",
            ],
            "given": [
                'a user with email "alice@example.com" exists',
                'the user\'s password hash corresponds to password "correct-password"',
            ],
            "when": [
                'the client requests authentication with email "alice@example.com"',
                'the client submits password "incorrect-password"',
            ],
            "then": [
                "AuthenticationError is raised",
                "no authenticated user is returned",
            ],
        },
        {
            "scenario": "Authentication when the user does not exist",
            "fqns": [
                "services.auth.AuthService",
                "services.auth.UserRepository",
                "services.auth.AuthenticationError",
            ],
            "given": [
                'no user with email "unknown@example.com" exists',
            ],
            "when": [
                'the client requests authentication with email "unknown@example.com"',
                'the client submits password "any-password"',
            ],
            "then": [
                "AuthenticationError is raised",
                "no authenticated user is returned",
            ],
        },
    ]


def test_parse_has_only_expected_sections(parsed_task: dict) -> None:
    assert set(parsed_task) == {
        "goal",
        "participants",
        "diagrams",
        "gherkins",
    }


def test_parse_all_participants_are_wrapped(parsed_task: dict) -> None:
    assert all(set(participant) == {"participant"} for participant in parsed_task["participants"])


def test_parse_participant_fqns(parsed_task: dict) -> None:
    assert [entry["participant"]["fqn"] for entry in parsed_task["participants"]] == [
        "services.auth.AuthService",
        "services.auth.UserRepository",
        "services.auth.AuthenticationError",
        "models.user.User",
    ]


def test_parse_gherkin_scenario_count(parsed_task: dict) -> None:
    assert len(parsed_task["gherkins"]) == 3
