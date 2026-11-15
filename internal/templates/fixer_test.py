from jinja2 import Template

from internal.templates.fixer import (
    FIXER_FINAL,
    FIXER_SYSTEM,
    FIXER_USER_TEMPLATE,
)


def test_fixer_templates_are_jinja_templates():
    assert isinstance(FIXER_SYSTEM, Template)
    assert isinstance(FIXER_USER_TEMPLATE, Template)
    assert isinstance(FIXER_FINAL, Template)


def test_fixer_system_contains_role_and_instructions():
    result = FIXER_SYSTEM.render()

    assert "You are Fixer" in result
    assert "Analyze the current test results" in result
    assert "identify the causes of failures" in result
    assert "Fix the root cause of each failure." in result
    assert "Preserve the task requirements and participant interfaces." in result
    assert "Produce complete file contents for every created or modified file." in result


def test_fixer_user_template_renders_context():
    implementation_files = [
        {
            "path": "src/service.py",
            "content": "class Service:\n    pass\n",
        },
    ]
    test_files = [
        {
            "path": "tests/test_service.py",
            "content": "def test_service():\n    assert True\n",
        },
    ]
    tester_agent_results = {
        "summary": "One test failed.",
        "status": "failed",
    }
    skills = [
        {
            "name": "python-testing",
            "content": "Write deterministic tests.",
        },
    ]

    result = FIXER_USER_TEMPLATE.render(
        goal="Implement checkout service.",
        current_fqn="checkout.CheckoutService",
        implementation_files=implementation_files,
        test_files=test_files,
        tester_agent_results=tester_agent_results,
        constitution="Follow KISS and SRP.",
        skills=skills,
    )

    assert "# Goal" in result
    assert "Implement checkout service." in result
    assert "# Current Participant" in result
    assert "checkout.CheckoutService" in result
    assert "# Implementation Files" in result
    assert "src/service.py" in result
    assert "class Service:" in result
    assert "# Test Files" in result
    assert "tests/test_service.py" in result
    assert "def test_service():" in result
    assert "# Tester Report" in result
    assert "One test failed." in result
    assert "# Project Constitution" in result
    assert "Follow KISS and SRP." in result
    assert "# Available Skills" in result
    assert "python-testing" in result
    assert "Write deterministic tests." in result


def test_fixer_user_template_renders_empty_collections():
    result = FIXER_USER_TEMPLATE.render(
        goal="Implement checkout service.",
        current_fqn="checkout.CheckoutService",
        implementation_files=[],
        test_files=[],
        tester_agent_results={},
        constitution="",
        skills=[],
    )

    assert "# Implementation Files" in result
    assert "# Test Files" in result
    assert "# Tester Report" in result
    assert "# Available Skills" in result
    assert "_ (none) _" in result


def test_fixer_user_template_renders_missing_values():
    result = FIXER_USER_TEMPLATE.render()

    assert "# Goal" in result
    assert "# Current Participant" in result
    assert "# Implementation Files" in result
    assert "# Test Files" in result
    assert "# Tester Report" in result
    assert "# Project Constitution" in result
    assert "# Available Skills" in result
    assert "_ (none) _" in result


def test_fixer_final_contains_json_response_schema():
    result = FIXER_FINAL.render()

    assert "Return the fixing results as a JSON object" in result
    assert '"summary":' in result
    assert '"files":' in result
    assert '"path":' in result
    assert '"content":' in result
    assert '"notes":' in result
    assert "Include every created or modified file" in result
    assert "Provide the complete final contents of each file." in result
    assert "Return only the JSON object." in result
