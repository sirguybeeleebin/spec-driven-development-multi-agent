from jinja2 import Template

from internal.templates.tester import (
    TESTER_FINAL,
    TESTER_SYSTEM,
    TESTER_USER_TEMPLATE,
)


def test_tester_templates_are_jinja_templates():
    assert isinstance(TESTER_SYSTEM, Template)
    assert isinstance(TESTER_USER_TEMPLATE, Template)
    assert isinstance(TESTER_FINAL, Template)


def test_tester_system_contains_role_and_instructions():
    result = TESTER_SYSTEM.render()

    assert "You are Tester" in result
    assert "Create tests that verify the behavior described by the current Gherkin scenario" in result
    assert "current Gherkin scenario" in result
    assert "Verify observable behavior through the specified interfaces." in result
    assert "Keep tests independent and deterministic." in result
    assert "Cover all Given, When, and Then steps." in result
    assert "Produce complete file contents for every created or modified test file." in result


def test_tester_user_template_renders_gherkin_scenario():
    result = TESTER_USER_TEMPLATE.render(
        current_gherkin={
            "scenario": "Successful checkout",
            "fqns": [
                "checkout.CheckoutService",
                "checkout.PaymentGateway",
            ],
            "given": [
                "the cart contains valid items",
                "the payment gateway is available",
            ],
            "when": [
                "the customer completes checkout",
            ],
            "then": [
                "an order is created",
                "the payment is authorized",
            ],
        },
        participants=[],
        sequence={},
        skills=[],
    )

    assert "# Current Gherkin Scenario" in result
    assert "Scenario: Successful checkout" in result
    assert "# FQNs" in result
    assert "checkout.CheckoutService" in result
    assert "checkout.PaymentGateway" in result
    assert "Given the cart contains valid items" in result
    assert "Given the payment gateway is available" in result
    assert "When the customer completes checkout" in result
    assert "Then an order is created" in result
    assert "Then the payment is authorized" in result


def test_tester_user_template_renders_only_interfaces_for_scenario_fqns():
    participants = [
        {
            "fqn": "checkout.CheckoutService",
            "type": "class",
            "description": "Processes checkout requests.",
            "steps": ["Validate the cart."],
            "returns": "CheckoutResult",
            "interface_language": "python",
            "interface_code": "class CheckoutService:\n    def checkout(self, cart): ...",
        },
        {
            "fqn": "checkout.PaymentGateway",
            "type": "protocol",
            "description": "Authorizes payments.",
            "steps": ["Authorize payment."],
            "returns": "bool",
            "interface_language": "python",
            "interface_code": "class PaymentGateway: ...",
        },
        {
            "fqn": "checkout.NotificationService",
            "type": "class",
            "description": "Sends notifications.",
            "steps": ["Send confirmation."],
            "returns": "None",
            "interface_language": "python",
            "interface_code": "class NotificationService: ...",
        },
    ]

    result = TESTER_USER_TEMPLATE.render(
        current_gherkin={
            "scenario": "Successful checkout",
            "fqns": [
                "checkout.CheckoutService",
                "checkout.PaymentGateway",
            ],
            "given": [],
            "when": [],
            "then": [],
        },
        participants=participants,
        sequence={},
        skills=[],
    )

    interface_section = result.split("# Participant Interfaces", 1)[1].split(
        "# Sequence",
        1,
    )[0]

    assert "checkout.CheckoutService" in interface_section
    assert "Processes checkout requests." in interface_section
    assert "class CheckoutService:" in interface_section

    assert "checkout.PaymentGateway" in interface_section
    assert "Authorizes payments." in interface_section
    assert "class PaymentGateway: ..." in interface_section

    assert "checkout.NotificationService" not in interface_section
    assert "Sends notifications." not in interface_section


def test_tester_user_template_renders_sequence():
    result = TESTER_USER_TEMPLATE.render(
        current_gherkin={
            "scenario": "Successful checkout",
            "fqns": [],
            "given": [],
            "when": [],
            "then": [],
        },
        participants=[],
        sequence={
            "language": "mermaid",
            "code": "sequenceDiagram\n    Client->>CheckoutService: checkout()",
        },
        skills=[],
    )

    assert "# Sequence" in result
    assert "Language: mermaid" in result
    assert "Client->>CheckoutService: checkout()" in result


def test_tester_user_template_renders_skills():
    skills = [
        {
            "name": "pytest",
            "content": "Write independent and deterministic tests.",
        },
        {
            "name": "test-design",
            "content": "Verify observable behavior.",
        },
    ]

    result = TESTER_USER_TEMPLATE.render(
        current_gherkin={
            "scenario": "Successful checkout",
            "fqns": [],
            "given": [],
            "when": [],
            "then": [],
        },
        participants=[],
        sequence={},
        skills=skills,
    )

    assert "# Available Skills" in result
    assert '"name": "pytest"' in result
    assert '"content": "Write independent and deterministic tests."' in result
    assert '"name": "test-design"' in result
    assert '"content": "Verify observable behavior."' in result


def test_tester_user_template_renders_empty_collections():
    result = TESTER_USER_TEMPLATE.render(
        current_gherkin={
            "scenario": None,
            "fqns": [],
            "given": [],
            "when": [],
            "then": [],
        },
        participants=[],
        sequence=None,
        skills=[],
    )

    assert "# Current Gherkin Scenario" in result
    assert "Scenario: _ (none) _" in result
    assert "# FQNs" in result
    assert "# Participant Interfaces" in result
    assert "# Sequence" in result
    assert "# Available Skills" in result
    assert "_ (none) _" in result


def test_tester_user_template_renders_missing_values():
    result = TESTER_USER_TEMPLATE.render()

    assert "# Current Gherkin Scenario" in result
    assert "# Participant Interfaces" in result
    assert "# Sequence" in result
    assert "# Available Skills" in result
    assert "_ (none) _" in result


def test_tester_final_contains_json_response_schema():
    result = TESTER_FINAL.render()

    assert "Return the test results as a JSON object" in result
    assert '"summary":' in result
    assert '"files":' in result
    assert '"path":' in result
    assert '"content":' in result
    assert '"notes":' in result
    assert "Include every created or modified test file" in result
    assert "Provide the complete final contents of each file." in result
    assert "Include all files required to run the tests." in result
    assert "Return only the JSON object." in result
