from templates.tester import (
    TESTER_FINAL,
    TESTER_SYSTEM,
    TESTER_USER_TEMPLATE,
)


def test_tester_system_role():
    rendered = TESTER_SYSTEM.render()

    assert "Senior Software Developer" in rendered
    assert "testing software components" in rendered


def test_tester_system_goal():
    rendered = TESTER_SYSTEM.render()

    assert "Create tests for the current Gherkin scenario." in rendered
    assert "Given, When, and Then" in rendered
    assert "interfaces, definitions, and expected interactions" in rendered


def test_tester_system_current_gherkin_scenario():
    rendered = TESTER_SYSTEM.render()

    assert "## Current Gherkin Scenario" in rendered
    assert "**Scenario**" in rendered
    assert "**FQNs**" in rendered
    assert "**Given**" in rendered
    assert "**When**" in rendered
    assert "**Then**" in rendered


def test_tester_system_participant_fields():
    rendered = TESTER_SYSTEM.render()

    assert "## Participants" in rendered
    assert "**FQN**" in rendered
    assert "**Role**" in rendered
    assert "**Interface**" in rendered
    assert "**Definition**" in rendered
    assert "**Description**" in rendered
    assert "data structures and domain models" in rendered


def test_tester_system_diagram_types():
    rendered = TESTER_SYSTEM.render()

    assert "## Diagrams" in rendered
    assert "**Sequence Diagram**" in rendered
    assert "**Activity Diagram**" in rendered
    assert "message exchanges, and execution order" in rendered
    assert "workflows, decisions, and execution paths" in rendered


def test_tester_system_skills():
    rendered = TESTER_SYSTEM.render()

    assert "## Skills" in rendered
    assert "additional knowledge, instructions, and capabilities relevant to testing" in rendered
    assert "additional expertise that can be loaded when required" in rendered


def test_tester_system_test_creation_and_execution():
    rendered = TESTER_SYSTEM.render()

    assert "# Test Creation and Execution" in rendered
    assert "Load the `testing` Skill and follow its instructions." in rendered
    assert "Analyze the current Gherkin scenario, participants, interfaces, definitions, and diagrams." in rendered
    assert "Derive test cases from the current scenario's Given, When, and Then steps." in rendered
    assert "Load and follow the instructions in the required specialized Skills." in rendered
    assert "Create tests using the project's existing testing conventions." in rendered
    assert "Exercise the relevant components and interactions." in rendered
    assert "Execute the created tests." in rendered
    assert "Inspect test results and execution errors." in rendered
    assert "Evaluate test coverage of the expected behavior described by the current scenario." in rendered


def test_tester_system_test_quality():
    rendered = TESTER_SYSTEM.render()

    assert "# Test Quality" in rendered
    assert "Exercise the intended component or application boundary." in rendered
    assert "Verify a meaningful behavioral contract." in rendered
    assert "Detect incorrect behavior." in rendered
    assert "Confirm correct behavior." in rendered
    assert "Provide reliable and meaningful assertions." in rendered
    assert "Follow the project's testing conventions." in rendered


def test_tester_system_completion():
    rendered = TESTER_SYSTEM.render()

    assert "# Completion" in rendered
    assert "The testing Skill has been loaded and followed." in rendered
    assert "Required specialized Skills have been loaded and followed." in rendered
    assert "Tests for the current Gherkin scenario have been created." in rendered
    assert "Tests have been executed or execution results have been documented." in rendered
    assert "Expected behavior coverage has been evaluated." in rendered
    assert "Results have been accurately documented." in rendered
    assert "Return the test report using the required output format." in rendered


def test_tester_user_template_scenario():
    rendered = TESTER_USER_TEMPLATE.render(
        context={
            "current_gherkin": {
                "scenario": "Successful user authentication",
                "fqns": [],
                "given": [],
                "when": [],
                "then": [],
            },
            "participants": [],
            "diagrams": [],
            "skills": [],
        }
    )

    assert "# Current Gherkin Scenario" in rendered
    assert "## Scenario: Successful user authentication" in rendered


def test_tester_user_template_fqns():
    rendered = TESTER_USER_TEMPLATE.render(
        context={
            "current_gherkin": {
                "scenario": "Successful user authentication",
                "fqns": [
                    "app.auth.AuthenticationService",
                    "app.auth.UserRepository",
                ],
                "given": [],
                "when": [],
                "then": [],
            },
            "participants": [],
            "diagrams": [],
            "skills": [],
        }
    )

    assert "### FQNs" in rendered
    assert "`app.auth.AuthenticationService`" in rendered
    assert "`app.auth.UserRepository`" in rendered


def test_tester_user_template_given_steps():
    rendered = TESTER_USER_TEMPLATE.render(
        context={
            "current_gherkin": {
                "scenario": "Successful user authentication",
                "fqns": [],
                "given": [
                    "A registered user exists.",
                    "The user has a valid password.",
                ],
                "when": [],
                "then": [],
            },
            "participants": [],
            "diagrams": [],
            "skills": [],
        }
    )

    assert "### Given" in rendered
    assert "A registered user exists." in rendered
    assert "The user has a valid password." in rendered


def test_tester_user_template_when_steps():
    rendered = TESTER_USER_TEMPLATE.render(
        context={
            "current_gherkin": {
                "scenario": "Successful user authentication",
                "fqns": [],
                "given": [],
                "when": [
                    "The user submits valid credentials.",
                ],
                "then": [],
            },
            "participants": [],
            "diagrams": [],
            "skills": [],
        }
    )

    assert "### When" in rendered
    assert "The user submits valid credentials." in rendered


def test_tester_user_template_then_steps():
    rendered = TESTER_USER_TEMPLATE.render(
        context={
            "current_gherkin": {
                "scenario": "Successful user authentication",
                "fqns": [],
                "given": [],
                "when": [],
                "then": [
                    "The authentication succeeds.",
                    "The user receives an access token.",
                ],
            },
            "participants": [],
            "diagrams": [],
            "skills": [],
        }
    )

    assert "### Then" in rendered
    assert "The authentication succeeds." in rendered
    assert "The user receives an access token." in rendered


def test_tester_user_template_complete_gherkin_scenario():
    rendered = TESTER_USER_TEMPLATE.render(
        context={
            "current_gherkin": {
                "scenario": "Successful user authentication",
                "fqns": [
                    "app.auth.AuthenticationService",
                    "app.auth.UserRepository",
                ],
                "given": [
                    "A registered user exists.",
                ],
                "when": [
                    "The user submits valid credentials.",
                ],
                "then": [
                    "The authentication succeeds.",
                ],
            },
            "participants": [],
            "diagrams": [],
            "skills": [],
        }
    )

    assert "## Scenario: Successful user authentication" in rendered
    assert "`app.auth.AuthenticationService`" in rendered
    assert "`app.auth.UserRepository`" in rendered
    assert "A registered user exists." in rendered
    assert "The user submits valid credentials." in rendered
    assert "The authentication succeeds." in rendered


def test_tester_user_template_participant_selection():
    rendered = TESTER_USER_TEMPLATE.render(
        context={
            "current_gherkin": {
                "scenario": "Successful user authentication",
                "fqns": ["app.auth.AuthenticationService"],
                "given": [],
                "when": [],
                "then": [],
            },
            "participants": [
                {
                    "participant": {
                        "fqn": "app.auth.AuthenticationService",
                    }
                },
                {
                    "participant": {
                        "fqn": "app.auth.UserRepository",
                    }
                },
            ],
            "diagrams": [],
            "skills": [],
        }
    )

    assert "app.auth.AuthenticationService" in rendered
    assert "app.auth.UserRepository" not in rendered


def test_tester_user_template_participant_role():
    rendered = TESTER_USER_TEMPLATE.render(
        context={
            "current_gherkin": {
                "scenario": "Successful user authentication",
                "fqns": ["app.auth.AuthenticationService"],
                "given": [],
                "when": [],
                "then": [],
            },
            "participants": [
                {
                    "participant": {
                        "fqn": "app.auth.AuthenticationService",
                        "role": "target",
                    }
                }
            ],
            "diagrams": [],
            "skills": [],
        }
    )

    assert "Role: `target`" in rendered


def test_tester_user_template_participant_interface():
    rendered = TESTER_USER_TEMPLATE.render(
        context={
            "current_gherkin": {
                "scenario": "Successful user authentication",
                "fqns": ["app.auth.AuthenticationService"],
                "given": [],
                "when": [],
                "then": [],
            },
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

    assert "### Interface" in rendered
    assert "authenticate(username: str, password: str) -> User" in rendered


def test_tester_user_template_participant_definition():
    rendered = TESTER_USER_TEMPLATE.render(
        context={
            "current_gherkin": {
                "scenario": "Successful user authentication",
                "fqns": ["app.auth.User"],
                "given": [],
                "when": [],
                "then": [],
            },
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

    assert "### Definition" in rendered
    assert "User(id: UUID, username: str)" in rendered


def test_tester_user_template_participant_description():
    rendered = TESTER_USER_TEMPLATE.render(
        context={
            "current_gherkin": {
                "scenario": "Successful user authentication",
                "fqns": ["app.auth.UserRepository"],
                "given": [],
                "when": [],
                "then": [],
            },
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

    assert "### Description" in rendered
    assert "Provides persistent storage for users." in rendered


def test_tester_user_template_participant_optional_fields():
    rendered = TESTER_USER_TEMPLATE.render(
        context={
            "current_gherkin": {
                "scenario": "Successful user authentication",
                "fqns": ["app.auth.User"],
                "given": [],
                "when": [],
                "then": [],
            },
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

    assert "## app.auth.User" in rendered
    assert "### Interface" not in rendered
    assert "### Definition" not in rendered
    assert "### Description" not in rendered


def test_tester_user_template_multiple_participants():
    rendered = TESTER_USER_TEMPLATE.render(
        context={
            "current_gherkin": {
                "scenario": "Successful user authentication",
                "fqns": [
                    "app.auth.AuthenticationService",
                    "app.auth.UserRepository",
                ],
                "given": [],
                "when": [],
                "then": [],
            },
            "participants": [
                {
                    "participant": {
                        "fqn": "app.auth.AuthenticationService",
                    }
                },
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
            "skills": [],
        }
    )

    assert "app.auth.AuthenticationService" in rendered
    assert "app.auth.UserRepository" in rendered
    assert "app.auth.PasswordHasher" not in rendered


def test_tester_user_template_sequence_diagram():
    rendered = TESTER_USER_TEMPLATE.render(
        context={
            "current_gherkin": {
                "scenario": "Successful user authentication",
                "fqns": [],
                "given": [],
                "when": [],
                "then": [],
            },
            "participants": [],
            "diagrams": [
                {
                    "sequence": "Client->>AuthenticationService: authenticate()",
                }
            ],
            "skills": [],
        }
    )

    assert "# Diagrams" in rendered
    assert "## Sequence" in rendered
    assert "```mermaid" in rendered
    assert "Client->>AuthenticationService: authenticate()" in rendered


def test_tester_user_template_activity_diagram():
    rendered = TESTER_USER_TEMPLATE.render(
        context={
            "current_gherkin": {
                "scenario": "Successful user authentication",
                "fqns": [],
                "given": [],
                "when": [],
                "then": [],
            },
            "participants": [],
            "diagrams": [
                {
                    "activity": "start --> authenticate --> finish",
                }
            ],
            "skills": [],
        }
    )

    assert "## Activity" in rendered
    assert "```mermaid" in rendered
    assert "start --> authenticate --> finish" in rendered


def test_tester_user_template_multiple_diagrams():
    rendered = TESTER_USER_TEMPLATE.render(
        context={
            "current_gherkin": {
                "scenario": "Successful user authentication",
                "fqns": [],
                "given": [],
                "when": [],
                "then": [],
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
            "skills": [],
        }
    )

    assert "## Sequence" in rendered
    assert "## Activity" in rendered
    assert "Client->>Service: authenticate()" in rendered
    assert "start --> finish" in rendered


def test_tester_user_template_empty_diagrams():
    rendered = TESTER_USER_TEMPLATE.render(
        context={
            "current_gherkin": {
                "scenario": "Successful user authentication",
                "fqns": [],
                "given": [],
                "when": [],
                "then": [],
            },
            "participants": [],
            "diagrams": [],
            "skills": [],
        }
    )

    assert "# Diagrams" in rendered
    assert "```mermaid" not in rendered


def test_tester_user_template_available_skills():
    rendered = TESTER_USER_TEMPLATE.render(
        context={
            "current_gherkin": {
                "scenario": "Successful user authentication",
                "fqns": [],
                "given": [],
                "when": [],
                "then": [],
            },
            "participants": [],
            "diagrams": [],
            "skills": [
                {
                    "name": "testing",
                    "description": "Testing strategy and project conventions.",
                },
                {
                    "name": "pytest",
                    "description": "Pytest-specific testing guidance.",
                },
            ],
        }
    )

    assert "# Available Skills" in rendered
    assert "testing" in rendered
    assert "Testing strategy and project conventions." in rendered
    assert "pytest" in rendered
    assert "Pytest-specific testing guidance." in rendered


def test_tester_user_template_empty_skills():
    rendered = TESTER_USER_TEMPLATE.render(
        context={
            "current_gherkin": {
                "scenario": "Successful user authentication",
                "fqns": [],
                "given": [],
                "when": [],
                "then": [],
            },
            "participants": [],
            "diagrams": [],
            "skills": [],
        }
    )

    assert "# Available Skills" in rendered
    assert "No additional skills are available." in rendered


def test_tester_final_json_structure():
    rendered = TESTER_FINAL.render()

    assert "# Test Report" in rendered
    assert '"summary":' in rendered
    assert '"files": [' in rendered
    assert '"notes": [' in rendered


def test_tester_final_file_fields():
    rendered = TESTER_FINAL.render()

    assert '"path":' in rendered
    assert '"description":' in rendered
    assert "Path relative to the project workspace." in rendered
    assert "Description of the test file and the behavior it verifies." in rendered


def test_tester_final_requirements():
    rendered = TESTER_FINAL.render()

    assert "Include test files created or updated during the current task." in rendered
    assert "Describe the behavior verified by each file." in rendered
    assert "Report actual test execution results." in rendered
    assert "Include relevant failures, uncovered behavior, and execution limitations in notes." in rendered
    assert "Return valid JSON." in rendered
    assert "Return only the completed JSON object." in rendered
