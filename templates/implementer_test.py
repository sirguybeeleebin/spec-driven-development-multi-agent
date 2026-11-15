from templates.implementer import (
    IMPLEMENTER_FINAL,
    IMPLEMENTER_SYSTEM,
    IMPLEMENTER_USER_TEMPLATE,
)


def test_implementer_system_role():
    rendered = IMPLEMENTER_SYSTEM.render()

    assert "Senior Software Developer" in rendered
    assert "implementing a software component" in rendered


def test_implementer_system_goal():
    rendered = IMPLEMENTER_SYSTEM.render()

    assert "Implement the current participant" in rendered
    assert "task specification" in rendered
    assert "project constitution" in rendered
    assert "research findings" in rendered
    assert "development skills" in rendered


def test_implementer_system_participant_fields():
    rendered = IMPLEMENTER_SYSTEM.render()

    assert "**FQN**" in rendered
    assert "**Role**" in rendered
    assert "**Interface**" in rendered
    assert "**Definition**" in rendered
    assert "**Description**" in rendered


def test_implementer_system_related_participants():
    rendered = IMPLEMENTER_SYSTEM.render()

    assert "Related participants provide dependency and integration context." in rendered
    assert "Use their interfaces, definitions, and descriptions" in rendered


def test_implementer_system_diagram_types():
    rendered = IMPLEMENTER_SYSTEM.render()

    assert "**Sequence Diagram**" in rendered
    assert "**Activity Diagram**" in rendered
    assert "message exchanges, and execution order" in rendered
    assert "workflows, decisions, and execution paths" in rendered


def test_implementer_system_constitution():
    rendered = IMPLEMENTER_SYSTEM.render()

    assert "## Constitution" in rendered
    assert "project-wide development principles" in rendered
    assert "architectural requirements" in rendered
    assert "coding conventions" in rendered
    assert "implementation constraints" in rendered


def test_implementer_system_research_findings():
    rendered = IMPLEMENTER_SYSTEM.render()

    assert "## Research Findings" in rendered
    assert "existing components" in rendered
    assert "implementations" in rendered
    assert "source files" in rendered
    assert "dependencies" in rendered
    assert "interactions" in rendered
    assert "discrepancies" in rendered


def test_implementer_system_skills():
    rendered = IMPLEMENTER_SYSTEM.render()

    assert "## Skills" in rendered
    assert "project conventions" in rendered
    assert "architectural principles" in rendered
    assert "technologies" in rendered
    assert "domain-specific knowledge" in rendered


def test_implementer_system_implementation_approach():
    rendered = IMPLEMENTER_SYSTEM.render()

    assert "# Implementation Approach" in rendered
    assert "Analyze the task goal and current participant specification." in rendered
    assert "Examine the research findings relevant to the current participant." in rendered
    assert "Identify existing implementations and source files relevant to the current participant." in rendered
    assert "Examine related participants and their interfaces, definitions, and descriptions." in rendered
    assert "Analyze expected interactions using the supplied diagrams." in rendered
    assert "Load and follow the relevant development Skills." in rendered
    assert "Implement the current participant according to the specification and project architecture." in rendered
    assert "Ensure compatibility with related participants." in rendered
    assert "Verify that the implementation satisfies the current participant's specified contract." in rendered


def test_implementer_user_template_goal():
    rendered = IMPLEMENTER_USER_TEMPLATE.render(
        context={
            "goal": "Implement user authentication.",
            "current_participant": {
                "fqn": "app.auth.AuthenticationService",
            },
            "participants": [],
            "diagrams": [],
            "constitution": "Follow clean architecture.",
            "results": {"researcher": None},
            "skills": [],
        }
    )

    assert "# Task Specification" in rendered
    assert "## Goal" in rendered
    assert "Implement user authentication." in rendered


def test_implementer_user_template_current_participant():
    rendered = IMPLEMENTER_USER_TEMPLATE.render(
        context={
            "goal": "Implement user authentication.",
            "current_participant": {
                "fqn": "app.auth.AuthenticationService",
                "role": "target",
            },
            "participants": [],
            "diagrams": [],
            "constitution": "Follow clean architecture.",
            "results": {"researcher": None},
            "skills": [],
        }
    )

    assert "## Current Participant" in rendered
    assert "### app.auth.AuthenticationService" in rendered
    assert "Role: `target`" in rendered


def test_implementer_user_template_current_participant_interface():
    rendered = IMPLEMENTER_USER_TEMPLATE.render(
        context={
            "goal": "Implement user authentication.",
            "current_participant": {
                "fqn": "app.auth.AuthenticationService",
                "interface": "authenticate(username: str, password: str) -> User",
            },
            "participants": [],
            "diagrams": [],
            "constitution": "Follow clean architecture.",
            "results": {"researcher": None},
            "skills": [],
        }
    )

    assert "#### Interface" in rendered
    assert "authenticate(username: str, password: str) -> User" in rendered


def test_implementer_user_template_current_participant_definition():
    rendered = IMPLEMENTER_USER_TEMPLATE.render(
        context={
            "goal": "Implement user authentication.",
            "current_participant": {
                "fqn": "app.auth.User",
                "definition": "User(id: UUID, username: str)",
            },
            "participants": [],
            "diagrams": [],
            "constitution": "Follow clean architecture.",
            "results": {"researcher": None},
            "skills": [],
        }
    )

    assert "#### Definition" in rendered
    assert "User(id: UUID, username: str)" in rendered


def test_implementer_user_template_current_participant_description():
    rendered = IMPLEMENTER_USER_TEMPLATE.render(
        context={
            "goal": "Implement user authentication.",
            "current_participant": {
                "fqn": "app.auth.UserRepository",
                "description": "Provides persistent storage for users.",
            },
            "participants": [],
            "diagrams": [],
            "constitution": "Follow clean architecture.",
            "results": {"researcher": None},
            "skills": [],
        }
    )

    assert "#### Description" in rendered
    assert "Provides persistent storage for users." in rendered


def test_implementer_user_template_current_participant_optional_fields():
    rendered = IMPLEMENTER_USER_TEMPLATE.render(
        context={
            "goal": "Implement user authentication.",
            "current_participant": {
                "fqn": "app.auth.User",
            },
            "participants": [],
            "diagrams": [],
            "constitution": "Follow clean architecture.",
            "results": {"researcher": None},
            "skills": [],
        }
    )

    assert "### app.auth.User" in rendered
    assert "#### Interface" not in rendered
    assert "#### Definition" not in rendered
    assert "#### Description" not in rendered


def test_implementer_user_template_related_participants():
    rendered = IMPLEMENTER_USER_TEMPLATE.render(
        context={
            "goal": "Implement user authentication.",
            "current_participant": {
                "fqn": "app.auth.AuthenticationService",
            },
            "participants": [
                {
                    "participant": {
                        "fqn": "app.auth.AuthenticationService",
                        "role": "target",
                    }
                },
                {
                    "participant": {
                        "fqn": "app.auth.UserRepository",
                        "role": "related",
                    }
                },
            ],
            "diagrams": [],
            "constitution": "Follow clean architecture.",
            "results": {"researcher": None},
            "skills": [],
        }
    )

    assert "## Related Participants" in rendered
    assert "app.auth.UserRepository" in rendered
    assert "app.auth.AuthenticationService" not in rendered.split("## Related Participants", 1)[1]


def test_implementer_user_template_related_participant_fields():
    rendered = IMPLEMENTER_USER_TEMPLATE.render(
        context={
            "goal": "Implement user authentication.",
            "current_participant": {
                "fqn": "app.auth.AuthenticationService",
            },
            "participants": [
                {
                    "participant": {
                        "fqn": "app.auth.UserRepository",
                        "role": "related",
                        "interface": "get_by_username(username: str) -> User",
                        "definition": "UserRepository",
                        "description": "Provides user persistence.",
                    }
                }
            ],
            "diagrams": [],
            "constitution": "Follow clean architecture.",
            "results": {"researcher": None},
            "skills": [],
        }
    )

    assert "app.auth.UserRepository" in rendered
    assert "Role: `related`" in rendered
    assert "#### Interface" in rendered
    assert "get_by_username(username: str) -> User" in rendered
    assert "#### Definition" in rendered
    assert "UserRepository" in rendered
    assert "#### Description" in rendered
    assert "Provides user persistence." in rendered


def test_implementer_user_template_multiple_related_participants():
    rendered = IMPLEMENTER_USER_TEMPLATE.render(
        context={
            "goal": "Implement user authentication.",
            "current_participant": {
                "fqn": "app.auth.AuthenticationService",
            },
            "participants": [
                {
                    "participant": {
                        "fqn": "app.auth.UserRepository",
                    }
                },
                {
                    "participant": {
                        "fqn": "app.auth.PasswordHasher",
                    }
                },
            ],
            "diagrams": [],
            "constitution": "Follow clean architecture.",
            "results": {"researcher": None},
            "skills": [],
        }
    )

    assert "app.auth.UserRepository" in rendered
    assert "app.auth.PasswordHasher" in rendered


def test_implementer_user_template_sequence_diagram():
    rendered = IMPLEMENTER_USER_TEMPLATE.render(
        context={
            "goal": "Implement user authentication.",
            "current_participant": {
                "fqn": "app.auth.AuthenticationService",
            },
            "participants": [],
            "diagrams": [
                {
                    "sequence": "Client->>AuthenticationService: authenticate()",
                }
            ],
            "constitution": "Follow clean architecture.",
            "results": {"researcher": None},
            "skills": [],
        }
    )

    assert "## Diagrams" in rendered
    assert "### Sequence" in rendered
    assert "```mermaid" in rendered
    assert "Client->>AuthenticationService: authenticate()" in rendered


def test_implementer_user_template_activity_diagram():
    rendered = IMPLEMENTER_USER_TEMPLATE.render(
        context={
            "goal": "Implement user authentication.",
            "current_participant": {
                "fqn": "app.auth.AuthenticationService",
            },
            "participants": [],
            "diagrams": [
                {
                    "activity": "start --> authenticate --> finish",
                }
            ],
            "constitution": "Follow clean architecture.",
            "results": {"researcher": None},
            "skills": [],
        }
    )

    assert "### Activity" in rendered
    assert "```mermaid" in rendered
    assert "start --> authenticate --> finish" in rendered


def test_implementer_user_template_multiple_diagrams():
    rendered = IMPLEMENTER_USER_TEMPLATE.render(
        context={
            "goal": "Implement user authentication.",
            "current_participant": {
                "fqn": "app.auth.AuthenticationService",
            },
            "participants": [],
            "diagrams": [
                {
                    "sequence": "Client->>Service: authenticate()",
                },
                {
                    "activity": "start --> finish",
                },
            ],
            "constitution": "Follow clean architecture.",
            "results": {"researcher": None},
            "skills": [],
        }
    )

    assert "### Sequence" in rendered
    assert "### Activity" in rendered
    assert "Client->>Service: authenticate()" in rendered
    assert "start --> finish" in rendered


def test_implementer_user_template_empty_diagrams():
    rendered = IMPLEMENTER_USER_TEMPLATE.render(
        context={
            "goal": "Implement user authentication.",
            "current_participant": {
                "fqn": "app.auth.AuthenticationService",
            },
            "participants": [],
            "diagrams": [],
            "constitution": "Follow clean architecture.",
            "results": {"researcher": None},
            "skills": [],
        }
    )

    assert "## Diagrams" in rendered
    assert "```mermaid" not in rendered


def test_implementer_user_template_project_constitution():
    rendered = IMPLEMENTER_USER_TEMPLATE.render(
        context={
            "goal": "Implement user authentication.",
            "current_participant": {
                "fqn": "app.auth.AuthenticationService",
            },
            "participants": [],
            "diagrams": [],
            "constitution": "Use dependency injection and clean architecture.",
            "results": {"researcher": None},
            "skills": [],
        }
    )

    assert "## Project Constitution" in rendered
    assert "Use dependency injection and clean architecture." in rendered


def test_implementer_user_template_research_findings():
    rendered = IMPLEMENTER_USER_TEMPLATE.render(
        context={
            "goal": "Implement user authentication.",
            "current_participant": {
                "fqn": "app.auth.AuthenticationService",
            },
            "participants": [],
            "diagrams": [],
            "constitution": "Follow clean architecture.",
            "results": {
                "researcher": {
                    "final": {
                        "summary": "Authentication components already exist.",
                        "components": [],
                        "dependencies": [],
                        "notes": [],
                    }
                }
            },
            "skills": [],
        }
    )

    assert "## Research Findings" in rendered
    assert "Authentication components already exist." in rendered
    assert '"summary": "Authentication components already exist."' in rendered


def test_implementer_user_template_empty_research_findings():
    rendered = IMPLEMENTER_USER_TEMPLATE.render(
        context={
            "goal": "Implement user authentication.",
            "current_participant": {
                "fqn": "app.auth.AuthenticationService",
            },
            "participants": [],
            "diagrams": [],
            "constitution": "Follow clean architecture.",
            "results": {"researcher": None},
            "skills": [],
        }
    )

    assert "## Research Findings" in rendered
    assert "No research findings are available." in rendered


def test_implementer_user_template_available_skills():
    rendered = IMPLEMENTER_USER_TEMPLATE.render(
        context={
            "goal": "Implement user authentication.",
            "current_participant": {
                "fqn": "app.auth.AuthenticationService",
            },
            "participants": [],
            "diagrams": [],
            "constitution": "Follow clean architecture.",
            "results": {"researcher": None},
            "skills": [
                {
                    "name": "python-development",
                    "description": "Python project development conventions.",
                },
                {
                    "name": "clean-architecture",
                    "description": "Architectural implementation guidance.",
                },
            ],
        }
    )

    assert "## Available Skills" in rendered
    assert "python-development" in rendered
    assert "Python project development conventions." in rendered
    assert "clean-architecture" in rendered
    assert "Architectural implementation guidance." in rendered


def test_implementer_user_template_empty_skills():
    rendered = IMPLEMENTER_USER_TEMPLATE.render(
        context={
            "goal": "Implement user authentication.",
            "current_participant": {
                "fqn": "app.auth.AuthenticationService",
            },
            "participants": [],
            "diagrams": [],
            "constitution": "Follow clean architecture.",
            "results": {"researcher": None},
            "skills": [],
        }
    )

    assert "## Available Skills" in rendered
    assert "No additional skills are available." in rendered


def test_implementer_final_json_structure():
    rendered = IMPLEMENTER_FINAL.render()

    assert "# Implementation Report" in rendered
    assert '"summary":' in rendered
    assert '"files": [' in rendered
    assert '"notes": [' in rendered


def test_implementer_final_file_fields():
    rendered = IMPLEMENTER_FINAL.render()

    assert '"path":' in rendered
    assert '"description":' in rendered
    assert "Path relative to the project workspace." in rendered
    assert "Description of the created or modified file and its purpose." in rendered


def test_implementer_final_notes():
    rendered = IMPLEMENTER_FINAL.render()

    assert '"notes": [' in rendered
    assert "Additional implementation details and observations." in rendered
    assert "Return the completed JSON object." in rendered
