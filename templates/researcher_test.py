from templates.researcher import (
    RESEARCHER_FINAL,
    RESEARCHER_SYSTEM,
    RESEARCHER_USER_TEMPLATE,
)


def test_researcher_system_role():
    rendered = RESEARCHER_SYSTEM.render()

    assert "Senior Software Developer" in rendered
    assert "researching an existing software project" in rendered


def test_researcher_system_goal():
    rendered = RESEARCHER_SYSTEM.render()

    assert "Investigate the current state of the project" in rendered
    assert (
        "Identify existing components, implementations, dependencies, source files, interfaces, and interactions."
        in rendered
    )
    assert "Evaluate how the current project corresponds to the specification." in rendered


def test_researcher_system_participant_fields():
    rendered = RESEARCHER_SYSTEM.render()

    assert "**FQN**" in rendered
    assert "**Role**" in rendered
    assert "**Interface**" in rendered
    assert "**Definition**" in rendered
    assert "**Description**" in rendered
    assert "data structures and domain models" in rendered


def test_researcher_system_diagram_types():
    rendered = RESEARCHER_SYSTEM.render()

    assert "**Sequence Diagram**" in rendered
    assert "**Activity Diagram**" in rendered
    assert "message exchanges, and execution order" in rendered
    assert "workflows, decisions, and execution paths" in rendered


def test_researcher_system_skills():
    rendered = RESEARCHER_SYSTEM.render()

    assert "## Skills" in rendered
    assert "project conventions" in rendered
    assert "architectural principles" in rendered
    assert "technologies" in rendered
    assert "domain-specific knowledge" in rendered


def test_researcher_system_research_approach():
    rendered = RESEARCHER_SYSTEM.render()

    assert "# Research Approach" in rendered
    assert "Analyze the task goal and expected functionality." in rendered
    assert "Examine all participants, their roles, interfaces, definitions, and descriptions." in rendered
    assert "Identify project components corresponding to the specified participants." in rendered
    assert "Locate relevant source files and existing implementations." in rendered
    assert "Compare actual implementations with specified interfaces and definitions." in rendered
    assert "Examine component responsibilities and dependencies." in rendered
    assert "Trace interactions between components using the supplied diagrams." in rendered
    assert (
        "Identify implemented functionality, partial implementations, missing functionality, and discrepancies."
        in rendered
    )
    assert "Verify dependencies and interactions against the actual source code." in rendered
    assert "Support findings with evidence from project source code." in rendered


def test_researcher_system_expected_result():
    rendered = RESEARCHER_SYSTEM.render()

    assert "# Expected Result" in rendered
    assert "Summary of the current project state." in rendered
    assert "Identified components and their source file paths." in rendered
    assert "Implementation status of each component." in rendered
    assert "Discrepancies between existing implementations and the specification." in rendered
    assert "Verified dependencies and interactions between components." in rendered
    assert "Additional relevant findings and observations." in rendered


def test_researcher_user_template_goal():
    rendered = RESEARCHER_USER_TEMPLATE.render(
        context={
            "goal": "Implement user authentication.",
            "participants": [],
            "diagrams": [],
            "skills": [],
        }
    )

    assert "# Task Specification" in rendered
    assert "## Goal" in rendered
    assert "Implement user authentication." in rendered


def test_researcher_user_template_multiple_participants():
    rendered = RESEARCHER_USER_TEMPLATE.render(
        context={
            "goal": "Implement user authentication.",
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
            "skills": [],
        }
    )

    assert "app.auth.AuthenticationService" in rendered
    assert "app.auth.UserRepository" in rendered
    assert "Role: `target`" in rendered
    assert "Role: `related`" in rendered


def test_researcher_user_template_participant_interface():
    rendered = RESEARCHER_USER_TEMPLATE.render(
        context={
            "goal": "Implement user authentication.",
            "participants": [
                {
                    "participant": {
                        "fqn": "app.auth.AuthenticationService",
                        "interface": "authenticate(username: str, password: str) -> User",
                    }
                }
            ],
            "diagrams": [],
            "skills": [],
        }
    )

    assert "### app.auth.AuthenticationService" in rendered
    assert "#### Interface" in rendered
    assert "authenticate(username: str, password: str) -> User" in rendered


def test_researcher_user_template_participant_definition():
    rendered = RESEARCHER_USER_TEMPLATE.render(
        context={
            "goal": "Implement user authentication.",
            "participants": [
                {
                    "participant": {
                        "fqn": "app.auth.User",
                        "definition": "User(id: UUID, username: str)",
                    }
                }
            ],
            "diagrams": [],
            "skills": [],
        }
    )

    assert "### app.auth.User" in rendered
    assert "#### Definition" in rendered
    assert "User(id: UUID, username: str)" in rendered


def test_researcher_user_template_participant_description():
    rendered = RESEARCHER_USER_TEMPLATE.render(
        context={
            "goal": "Implement user authentication.",
            "participants": [
                {
                    "participant": {
                        "fqn": "app.auth.UserRepository",
                        "description": "Provides persistent storage for users.",
                    }
                }
            ],
            "diagrams": [],
            "skills": [],
        }
    )

    assert "### app.auth.UserRepository" in rendered
    assert "#### Description" in rendered
    assert "Provides persistent storage for users." in rendered


def test_researcher_user_template_participant_optional_fields():
    rendered = RESEARCHER_USER_TEMPLATE.render(
        context={
            "goal": "Implement user authentication.",
            "participants": [
                {
                    "participant": {
                        "fqn": "app.auth.User",
                    }
                }
            ],
            "diagrams": [],
            "skills": [],
        }
    )

    assert "### app.auth.User" in rendered
    assert "#### Interface" not in rendered
    assert "#### Definition" not in rendered
    assert "#### Description" not in rendered


def test_researcher_user_template_empty_participants():
    rendered = RESEARCHER_USER_TEMPLATE.render(
        context={
            "goal": "Implement user authentication.",
            "participants": [],
            "diagrams": [],
            "skills": [],
        }
    )

    assert "## Participants" in rendered
    assert "### app." not in rendered


def test_researcher_user_template_sequence_diagram():
    rendered = RESEARCHER_USER_TEMPLATE.render(
        context={
            "goal": "Implement user authentication.",
            "participants": [],
            "diagrams": [
                {
                    "sequence": "Client->>AuthenticationService: authenticate()",
                }
            ],
            "skills": [],
        }
    )

    assert "## Diagrams" in rendered
    assert "### Sequence" in rendered
    assert "```mermaid" in rendered
    assert "Client->>AuthenticationService: authenticate()" in rendered


def test_researcher_user_template_activity_diagram():
    rendered = RESEARCHER_USER_TEMPLATE.render(
        context={
            "goal": "Implement user authentication.",
            "participants": [],
            "diagrams": [
                {
                    "activity": "start --> authenticate --> finish",
                }
            ],
            "skills": [],
        }
    )

    assert "### Activity" in rendered
    assert "```mermaid" in rendered
    assert "start --> authenticate --> finish" in rendered


def test_researcher_user_template_multiple_diagrams():
    rendered = RESEARCHER_USER_TEMPLATE.render(
        context={
            "goal": "Implement user authentication.",
            "participants": [],
            "diagrams": [
                {
                    "sequence": "Client->>Service: authenticate()",
                },
                {
                    "activity": "start --> finish",
                },
            ],
            "skills": [],
        }
    )

    assert "### Sequence" in rendered
    assert "### Activity" in rendered
    assert "Client->>Service: authenticate()" in rendered
    assert "start --> finish" in rendered


def test_researcher_user_template_empty_diagrams():
    rendered = RESEARCHER_USER_TEMPLATE.render(
        context={
            "goal": "Implement user authentication.",
            "participants": [],
            "diagrams": [],
            "skills": [],
        }
    )

    assert "## Diagrams" in rendered
    assert "```mermaid" not in rendered


def test_researcher_user_template_available_skills():
    rendered = RESEARCHER_USER_TEMPLATE.render(
        context={
            "goal": "Implement user authentication.",
            "participants": [],
            "diagrams": [],
            "skills": [
                {
                    "name": "system-analysis",
                    "description": "Analyze system architecture.",
                },
                {
                    "name": "python-research",
                    "description": "Research Python implementations.",
                },
            ],
        }
    )

    assert "## Available Skills" in rendered
    assert "system-analysis" in rendered
    assert "Analyze system architecture." in rendered
    assert "python-research" in rendered
    assert "Research Python implementations." in rendered


def test_researcher_user_template_empty_skills():
    rendered = RESEARCHER_USER_TEMPLATE.render(
        context={
            "goal": "Implement user authentication.",
            "participants": [],
            "diagrams": [],
            "skills": [],
        }
    )

    assert "## Available Skills" in rendered
    assert "No additional skills are available." in rendered


def test_researcher_final_json_structure():
    rendered = RESEARCHER_FINAL.render()

    assert "# Research Report" in rendered
    assert '"summary":' in rendered
    assert '"components": [' in rendered
    assert '"dependencies": [' in rendered
    assert '"notes": [' in rendered


def test_researcher_final_component_fields():
    rendered = RESEARCHER_FINAL.render()

    assert '"fqn":' in rendered
    assert '"path":' in rendered
    assert '"description":' in rendered
    assert '"status": "implemented | partially_implemented | not_implemented"' in rendered
    assert '"changes": [' in rendered


def test_researcher_final_dependency_fields():
    rendered = RESEARCHER_FINAL.render()

    assert '"from":' in rendered
    assert '"to":' in rendered
    assert '"description":' in rendered


def test_researcher_final_notes():
    rendered = RESEARCHER_FINAL.render()

    assert '"notes": [' in rendered
    assert "Additional findings and observations." in rendered
    assert "Return the completed JSON object." in rendered
