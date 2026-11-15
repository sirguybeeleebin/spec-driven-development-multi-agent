# import asyncio

# import pytest
# from internal.factories.agent import AgentFactory

# from internal.context import Context


# @pytest.fixture
# def ctx(tmp_path):
#     return Context(
#         root=tmp_path,
#         queue=asyncio.Queue(),
#     )


# @pytest.fixture
# def config():
#     return {
#         "providers": {
#             "qwen": {
#                 "base_url": "http://192.168.50.236:8084/v1",
#                 "api_key": "ollama",
#                 "model": (
#                     "/home/konstantin/models/"
#                     "Qwen4-35B-A3B-UD-Q4_K_XL/UD-Q4_K_XL/"
#                     "Qwen4-35B-A3B-UD-Q4_K_XL-00001-of-00002.gguf"
#                 ),
#                 "temperature": 0.8,
#                 "top_p": 0.9,
#                 "frequency_penalty": 0.0,
#                 "presence_penalty": 0.0,
#                 "max_tokens": 100,
#             },
#         },
#         "agents": {
#             "system_designer": {
#                 "provider": "qwen",
#                 "max_iterations": 20,
#                 "tools": ["load_skill"],
#                 "skills": [
#                     "system-requirements-analysis",
#                     "nonfunctional-requirements-analysis",
#                     "system-context-design",
#                     "system-boundary-design",
#                     "architecture-style-selection",
#                     "container-design",
#                     "component-design",
#                     "architecture-relationship-design",
#                     "technology-selection",
#                     "data-and-state-design",
#                     "system-security-design",
#                     "system-integration-design",
#                     "deployment-architecture-design",
#                     "architecture-evaluation",
#                     "system-observability-design",
#                     "adr-authoring",
#                     "c4-diagram-design",
#                     "system-task-decomposition",
#                     "system-specification-validation",
#                 ],
#             },
#             "task_designer": {
#                 "provider": "qwen",
#                 "max_iterations": 15,
#                 "tools": ["load_skill"],
#                 "skills": [
#                     "task-requirements-analysis",
#                     "task-goal-design",
#                     "task-decomposition",
#                     "task-dependency-design",
#                     "participant-identification",
#                     "participant-definition-design",
#                     "participant-interface-design",
#                     "sequence-diagram-design",
#                     "activity-diagram-design",
#                     "gherkin-scenario-design",
#                     "task-specification-validation",
#                 ],
#             },
#             "researcher": {
#                 "provider": "qwen",
#                 "max_iterations": 10,
#                 "tools": ["read", "bash", "load_skill"],
#                 "skills": [
#                     "codebase-research",
#                     "implementation-impact-analysis",
#                 ],
#             },
#             "implementer": {
#                 "provider": "qwen",
#                 "max_iterations": 20,
#                 "tools": ["read", "append", "patch", "bash", "load_skill"],
#             },
#             "tester": {
#                 "provider": "qwen",
#                 "max_iterations": 10,
#                 "tools": ["read", "append", "patch", "bash", "load_skill"],
#                 "skills": ["testing"],
#             },
#             "fixer": {
#                 "provider": "qwen",
#                 "max_iterations": 15,
#                 "tools": ["read", "append", "patch", "bash", "load_skill"],
#                 "skills": [
#                     "failure-diagnosis",
#                     "failure-correction",
#                 ],
#             },
#         },
#     }


# @pytest.fixture
# def agent_factory():
#     return AgentFactory()


# @pytest.fixture
# def context():
#     task = {
#         "goal": "Implement user authentication functionality.",
#         "participants": [
#             {
#                 "participant": {
#                     "fqn": "services.auth.AuthService",
#                     "role": "target",
#                     "interface": """class AuthService:
#     def __init__(self, repository: UserRepository) -> None:
#         self.repository = repository

#     async def authenticate(self, email: str, password: str) -> User:
#         \"\"\"
#         Description:
#             Authenticates a user using email and password.

#         Steps:
#             1. Find the user through UserRepository.
#             2. If the user does not exist, raise AuthenticationError.
#             3. Verify the submitted password.
#             4. If the password is invalid, raise AuthenticationError.
#             5. Return the authenticated user.
#         \"\"\"""",
#                 }
#             },
#             {
#                 "participant": {
#                     "fqn": "services.auth.UserRepository",
#                     "role": "related",
#                     "interface": """from typing import Protocol


# class UserRepository(Protocol):
#     async def get_by_email(self, email: str) -> User | None:
#         \"\"\"
#         Description:
#             Finds a user by email address.

#         Steps:
#             1. Search for the user by email.
#             2. Return the found user or None.
#         \"\"\"

#     async def save(self, user: User) -> None:
#         \"\"\"
#         Description:
#             Saves a user in the repository.

#         Steps:
#             1. Save the provided user.
#         \"\"\"""",
#                 }
#             },
#             {
#                 "participant": {
#                     "fqn": "services.auth.AuthenticationError",
#                     "role": "target",
#                     "definition": """class AuthenticationError(Exception):
#     \"\"\"
#     Description:
#         Error indicating that user authentication failed.
#     \"\"\"""",
#                 }
#             },
#             {
#                 "participant": {
#                     "fqn": "models.user.User",
#                     "role": "target",
#                     "description": (
#                         "Represents an authenticated user with a unique "
#                         "identifier, name, email address, and password hash."
#                     ),
#                 }
#             },
#         ],
#         "diagrams": [
#             {
#                 "sequence_diagram": """sequenceDiagram
#     participant Client
#     participant AuthService
#     participant UserRepository

#     Client->>AuthService: authenticate(email, password)
#     AuthService->>UserRepository: get_by_email(email)
#     UserRepository-->>AuthService: User | None

#     alt User does not exist
#         AuthService-->>Client: AuthenticationError
#     else User exists
#         AuthService->>AuthService: verify password
#         alt Invalid password
#             AuthService-->>Client: AuthenticationError
#         else Valid password
#             AuthService-->>Client: User
#         end
#     end""",
#             },
#             {
#                 "activity_diagram": """flowchart TD
#     A[Receive email and password] --> B[Find user by email]
#     B --> C{User exists?}
#     C -->|No| D[Raise AuthenticationError]
#     C -->|Yes| E[Verify password]
#     E --> F{Password valid?}
#     F -->|No| D
#     F -->|Yes| G[Return User]""",
#             },
#         ],
#         "gherkins": [
#             {
#                 "scenario": "Successful authentication",
#                 "fqns": [
#                     "services.auth.AuthService",
#                     "services.auth.UserRepository",
#                     "models.user.User",
#                 ],
#                 "given": [
#                     'a user with email "alice@example.com" exists',
#                     'the user\'s password hash corresponds to password "correct-password"',
#                 ],
#                 "when": [
#                     'the client requests authentication with email "alice@example.com"',
#                     'the client submits password "correct-password"',
#                 ],
#                 "then": [
#                     "the authenticated user is returned",
#                     'the returned user\'s email is "alice@example.com"',
#                     "the returned user's identifier is not empty",
#                 ],
#             },
#             {
#                 "scenario": "Authentication with an incorrect password",
#                 "fqns": [
#                     "services.auth.AuthService",
#                     "services.auth.UserRepository",
#                     "services.auth.AuthenticationError",
#                     "models.user.User",
#                 ],
#                 "given": [
#                     'a user with email "alice@example.com" exists',
#                     'the user\'s password hash corresponds to password "correct-password"',
#                 ],
#                 "when": [
#                     'the client requests authentication with email "alice@example.com"',
#                     'the client submits password "incorrect-password"',
#                 ],
#                 "then": [
#                     "AuthenticationError is raised",
#                     "no authenticated user is returned",
#                 ],
#             },
#             {
#                 "scenario": "Authentication when the user does not exist",
#                 "fqns": [
#                     "services.auth.AuthService",
#                     "services.auth.UserRepository",
#                     "services.auth.AuthenticationError",
#                 ],
#                 "given": [
#                     'no user with email "unknown@example.com" exists',
#                 ],
#                 "when": [
#                     'the client requests authentication with email "unknown@example.com"',
#                     'the client submits password "any-password"',
#                 ],
#                 "then": [
#                     "AuthenticationError is raised",
#                     "no authenticated user is returned",
#                 ],
#             },
#         ],
#     }

#     return {
#         "task": task,
#         "constitution": """
# # Development Constitution

# ## Technology Stack

# - Python 3.12+.

# ## General Development Rules

# - Follow clean code principles.
# - Keep code simple, readable, and maintainable.
# - Follow the Single Responsibility Principle.
# - Avoid unnecessary abstractions and complexity.
# - Prefer composition over inheritance.
# - Use dependency injection for external dependencies.
# - Use typing.Protocol for defining interfaces.
# - Add type annotations.
# - Use descriptive names.
# - Handle errors explicitly.
# - Follow PEP 8 conventions.

# ## Commenting

# - Write meaningful comments.
# - Do not add comments that merely repeat the code.
# - Keep comments concise and up to date.

# ## Printing and Tracing

# - Use print() for debugging, tracing, and diagnostic output.
# - Do not remove print() statements.
# """,
#         "current_gherkin": task["gherkins"][0],
#     }
