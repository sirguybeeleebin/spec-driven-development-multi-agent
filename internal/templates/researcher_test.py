from jinja2 import Template

from internal.templates.researcher import (
    RESEARCHER_FINAL,
    RESEARCHER_SYSTEM,
    RESEARCHER_USER_TEMPLATE,
)


def test_researcher_templates_are_jinja_templates():
    assert isinstance(RESEARCHER_SYSTEM, Template)
    assert isinstance(RESEARCHER_USER_TEMPLATE, Template)
    assert isinstance(RESEARCHER_FINAL, Template)


def test_researcher_system_contains_role_and_instructions():
    result = RESEARCHER_SYSTEM.render()

    assert "You are Researcher" in result
    assert "Understand the task and the current state of the project." in result
    assert "Identify existing components related to the task" in result
    assert "Base project structure findings on the provided project tree." in result
    assert "Base implementation findings on the actual contents of files." in result
    assert "Distinguish verified facts from assumptions." in result


def test_researcher_user_template_renders_participants():
    participants = [
        {
            "fqn": "checkout.CheckoutService",
            "type": "class",
            "description": "Processes checkout requests.",
            "steps": [
                "Validate the cart.",
                "Calculate the total.",
            ],
            "returns": "CheckoutResult",
            "interface_language": "python",
            "interface_code": "class CheckoutService:\n    def checkout(self, cart): ...",
        },
        {
            "fqn": "checkout.PaymentGateway",
            "type": "protocol",
            "description": "Processes payments.",
            "steps": ["Authorize payment."],
            "returns": "bool",
            "interface_language": "python",
            "interface_code": "class PaymentGateway: ...",
        },
    ]

    result = RESEARCHER_USER_TEMPLATE.render(
        goal="Implement checkout service.",
        participants=participants,
        sequence={},
        skills=[],
        project_tree="src/\n  checkout.py",
    )

    assert "# Participants" in result
    assert "checkout.CheckoutService" in result
    assert "Processes checkout requests." in result
    assert "Validate the cart." in result
    assert "Calculate the total." in result
    assert "CheckoutResult" in result
    assert "Interface language: python" in result
    assert "class CheckoutService:" in result

    assert "checkout.PaymentGateway" in result
    assert "Processes payments." in result
    assert "Authorize payment." in result
    assert "class PaymentGateway: ..." in result


def test_researcher_user_template_renders_goal_sequence_and_project_tree():
    result = RESEARCHER_USER_TEMPLATE.render(
        goal="Implement checkout service.",
        participants=[],
        sequence={
            "language": "mermaid",
            "code": "sequenceDiagram\n    Client->>Service: checkout()",
        },
        skills=[],
        project_tree="src/\n  checkout.py\ntests/\n  test_checkout.py",
    )

    assert "# Goal" in result
    assert "Implement checkout service." in result
    assert "# Sequence" in result
    assert "Language: mermaid" in result
    assert "Client->>Service: checkout()" in result
    assert "# Project Tree" in result
    assert "src/" in result
    assert "checkout.py" in result
    assert "test_checkout.py" in result


def test_researcher_user_template_renders_skills():
    skills = [
        {
            "name": "python-research",
            "content": "Inspect existing implementations before changing them.",
        },
        {
            "name": "project-structure",
            "content": "Follow imports to identify dependencies.",
        },
    ]

    result = RESEARCHER_USER_TEMPLATE.render(
        goal="Investigate checkout service.",
        participants=[],
        sequence={},
        skills=skills,
        project_tree="src/",
    )

    assert "# Available Skills" in result
    assert '"name": "python-research"' in result
    assert '"content": "Inspect existing implementations before changing them."' in result
    assert '"name": "project-structure"' in result
    assert '"content": "Follow imports to identify dependencies."' in result


def test_researcher_user_template_renders_empty_collections():
    result = RESEARCHER_USER_TEMPLATE.render(
        goal="Investigate checkout service.",
        participants=[],
        sequence=None,
        skills=[],
        project_tree=None,
    )

    assert "# Participants" in result
    assert "# Sequence" in result
    assert "# Available Skills" in result
    assert "# Project Tree" in result
    assert "_ (none) _" in result


def test_researcher_user_template_renders_missing_values():
    result = RESEARCHER_USER_TEMPLATE.render()

    assert "# Goal" in result
    assert "# Participants" in result
    assert "# Sequence" in result
    assert "# Available Skills" in result
    assert "# Project Tree" in result
    assert "_ (none) _" in result


def test_researcher_final_contains_json_response_schema():
    result = RESEARCHER_FINAL.render()

    assert "Return the research results as a JSON object" in result
    assert '"summary":' in result
    assert '"components":' in result
    assert '"name":' in result
    assert '"path":' in result
    assert '"status":' in result
    assert '"implemented | needs_changes | not_implemented"' in result
    assert '"description":' in result
    assert '"changes":' in result
    assert '"dependencies":' in result
    assert '"from":' in result
    assert '"to":' in result
    assert '"notes":' in result
    assert "Return only the JSON object." in result
