from jinja2 import Template

from internal.templates.implementer import (
    IMPLEMENTER_FINAL,
    IMPLEMENTER_SYSTEM,
    IMPLEMENTER_USER_TEMPLATE,
)


def test_implementer_templates_are_jinja_templates():
    assert isinstance(IMPLEMENTER_SYSTEM, Template)
    assert isinstance(IMPLEMENTER_USER_TEMPLATE, Template)
    assert isinstance(IMPLEMENTER_FINAL, Template)


def test_implementer_system_contains_role_and_instructions():
    result = IMPLEMENTER_SYSTEM.render()

    assert "You are Implementer" in result
    assert "Implement the current participant" in result
    assert "research findings" in result
    assert "Preserve compatibility with related participants." in result
    assert "Produce complete file contents for every created or modified file." in result


def test_implementer_user_template_renders_current_participant():
    current_participant = {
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
    }

    result = IMPLEMENTER_USER_TEMPLATE.render(
        goal="Implement checkout service.",
        current_participant=current_participant,
        participants=[current_participant],
        sequence={
            "language": "mermaid",
            "code": "sequenceDiagram\n    Client->>CheckoutService: checkout()",
        },
        constitution="Follow KISS and SRP.",
        researcher_agent_results={
            "summary": "CheckoutService does not exist.",
            "notes": [],
        },
        skills=[],
    )

    assert "# Goal" in result
    assert "Implement checkout service." in result
    assert "# Current Participant" in result
    assert "checkout.CheckoutService" in result
    assert "Processes checkout requests." in result
    assert "Validate the cart." in result
    assert "Calculate the total." in result
    assert "CheckoutResult" in result
    assert "Interface language: python" in result
    assert "class CheckoutService:" in result


def test_implementer_user_template_excludes_current_participant_from_related():
    current_participant = {
        "fqn": "checkout.CheckoutService",
        "type": "class",
        "description": "Processes checkout requests.",
        "steps": [],
        "returns": "CheckoutResult",
        "interface_language": "python",
        "interface_code": "class CheckoutService: ...",
    }
    related_participant = {
        "fqn": "checkout.PaymentGateway",
        "type": "protocol",
        "description": "Processes payments.",
        "steps": ["Authorize payment."],
        "returns": "bool",
        "interface_language": "python",
        "interface_code": "class PaymentGateway: ...",
    }

    result = IMPLEMENTER_USER_TEMPLATE.render(
        goal="Implement checkout service.",
        current_participant=current_participant,
        participants=[current_participant, related_participant],
        sequence={},
        constitution="",
        researcher_agent_results={},
        skills=[],
    )

    related_section = result.split("# Related Participants", 1)[1].split(
        "# Sequence",
        1,
    )[0]

    assert "checkout.PaymentGateway" in related_section
    assert "Processes payments." in related_section
    assert "class PaymentGateway: ..." in related_section
    assert "checkout.CheckoutService" not in related_section


def test_implementer_user_template_renders_sequence_constitution_and_research():
    result = IMPLEMENTER_USER_TEMPLATE.render(
        goal="Implement checkout service.",
        current_participant=None,
        participants=[],
        sequence={
            "language": "mermaid",
            "code": "sequenceDiagram\n    Client->>Service: checkout()",
        },
        constitution="Follow dependency inversion.",
        researcher_agent_results={
            "summary": "Found an existing repository.",
            "components": [
                {
                    "name": "CheckoutRepository",
                    "status": "implemented",
                },
            ],
        },
        skills=[],
    )

    assert "# Sequence" in result
    assert "Language: mermaid" in result
    assert "Client->>Service: checkout()" in result
    assert "# Project Constitution" in result
    assert "Follow dependency inversion." in result
    assert "# Research Report" in result
    assert "Found an existing repository." in result
    assert "CheckoutRepository" in result


def test_implementer_user_template_renders_skills():
    skills = [
        {
            "name": "python-implementation",
            "content": "Use dependency injection.",
        },
        {
            "name": "clean-architecture",
            "content": "Keep dependencies pointing inward.",
        },
    ]

    result = IMPLEMENTER_USER_TEMPLATE.render(
        goal="Implement checkout service.",
        current_participant=None,
        participants=[],
        sequence={},
        constitution="",
        researcher_agent_results={},
        skills=skills,
    )

    assert '"name": "python-implementation"' in result
    assert '"content": "Use dependency injection."' in result
    assert '"name": "clean-architecture"' in result
    assert '"content": "Keep dependencies pointing inward."' in result


def test_implementer_user_template_renders_empty_values():
    result = IMPLEMENTER_USER_TEMPLATE.render(
        goal=None,
        current_participant=None,
        participants=[],
        sequence=None,
        constitution=None,
        researcher_agent_results=None,
        skills=[],
    )

    assert "# Current Participant" in result
    assert "# Related Participants" in result
    assert "# Sequence" in result
    assert "# Project Constitution" in result
    assert "# Research Report" in result
    assert "# Available Skills" in result
    assert "_ (none) _" in result


def test_implementer_user_template_renders_missing_values():
    result = IMPLEMENTER_USER_TEMPLATE.render()

    assert "# Goal" in result
    assert "# Current Participant" in result
    assert "# Related Participants" in result
    assert "# Sequence" in result
    assert "# Project Constitution" in result
    assert "# Research Report" in result
    assert "# Available Skills" in result
    assert "_ (none) _" in result


def test_implementer_final_contains_json_response_schema():
    result = IMPLEMENTER_FINAL.render()

    assert "Return the implementation results as a JSON object" in result
    assert '"summary":' in result
    assert '"files":' in result
    assert '"path":' in result
    assert '"content":' in result
    assert '"notes":' in result
    assert "Include every created or modified file" in result
    assert "Provide the complete final contents of each file." in result
    assert "Return only the JSON object." in result
