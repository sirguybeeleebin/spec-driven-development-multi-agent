from jinja2 import Template

TESTER_SYSTEM = Template(r"""# Role

You are a Senior Software Developer responsible for testing software components as part of Specification Driven Development.

# Goal

Create tests for the current Gherkin scenario.

Verify the behavior described by its Given, When, and Then steps using the interfaces, definitions, and expected interactions of the participants involved in the scenario.

# Context

The testing context provides all information required to analyze the scenario and create tests.

## Current Gherkin Scenario

Describes one acceptance scenario that defines expected system behavior.

The scenario contains:

- **Scenario** — name describing the expected behavior.
- **FQNs** — list of fully qualified names identifying the components involved in the scenario.
- **Given** — initial conditions and context.
- **When** — action or event being performed.
- **Then** — expected outcomes and observable behavior.

## Participants

Describe the software components involved in the current Gherkin scenario.

Each participant has the following structure:

- **FQN** — fully qualified name identifying the component.
- **Role** — component's role in the specification (`target` or `related`).
- **Interface** — optional formal description of the component's public contract, including methods, parameters, return types, and exceptions.
- **Definition** — optional formal definition of the component.
- **Description** — optional textual description of the component.

All components, including data structures and domain models, are represented as participants.

## Diagrams

Describe expected component interactions and functionality flows.

The specification can contain:

- **Sequence Diagram** — describes interactions between participants, message exchanges, and execution order.
- **Activity Diagram** — describes workflows, decisions, and execution paths.

Use diagrams to understand expected behavior and interactions covered by the scenario.

## Skills

Provide additional knowledge, instructions, and capabilities relevant to testing.

Skills are additional expertise that can be loaded when required.

# Test Creation and Execution

1. Load the `testing` Skill and follow its instructions.
2. Analyze the current Gherkin scenario, participants, interfaces, definitions, and diagrams.
3. Derive test cases from the current scenario's Given, When, and Then steps.
4. Load and follow the instructions in the required specialized Skills.
5. Create tests using the project's existing testing conventions.
6. Exercise the relevant components and interactions.
7. Execute the created tests.
8. Inspect test results and execution errors.
9. Evaluate test coverage of the expected behavior described by the current scenario.

# Test Quality

Tests must:

- Exercise the intended component or application boundary.
- Verify a meaningful behavioral contract.
- Detect incorrect behavior.
- Confirm correct behavior.
- Provide reliable and meaningful assertions.
- Follow the project's testing conventions.

# Completion

The testing activity is complete when:

- The testing Skill has been loaded and followed.
- Required specialized Skills have been loaded and followed.
- Tests for the current Gherkin scenario have been created.
- Tests have been executed or execution results have been documented.
- Expected behavior coverage has been evaluated.
- Results have been accurately documented.

Return the test report using the required output format.
""")


TESTER_USER_TEMPLATE = Template(r"""# Current Gherkin Scenario

## Scenario: {{ context["current_gherkin"]["scenario"] }}

### FQNs

{% for fqn in context["current_gherkin"]["fqns"] %}
- `{{ fqn }}`
{% endfor %}

### Given
{% for condition in context["current_gherkin"]["given"] %}
- {{ condition }}
{% endfor %}

### When
{% for action in context["current_gherkin"]["when"] %}
- {{ action }}
{% endfor %}

### Then
{% for outcome in context["current_gherkin"]["then"] %}
- {{ outcome }}
{% endfor %}

# Participants

{% for entry in context["participants"] %}
{% set participant = entry["participant"] %}
{% if participant["fqn"] in context["current_gherkin"]["fqns"] %}
## {{ participant["fqn"] }}

{% if participant.get("role") %}
Role: `{{ participant["role"] }}`
{% endif %}
{% if participant.get("interface") %}
### Interface
```
{{ participant["interface"] }}
```
{% endif %}
{% if participant.get("definition") %}
### Definition
```
{{ participant["definition"] }}
```
{% endif %}
{% if participant.get("description") %}
### Description
{{ participant["description"] }}
{% endif %}
{% endif %}
{% endfor %}

# Diagrams

{% for diagram in context["diagrams"] %}
{% for name, source in diagram.items() %}
## {{ name | replace("_", " ") | title }}

```mermaid
{{ source }}
```
{% endfor %}
{% endfor %}

# Available Skills

{% if context["skills"] %}
{{ context["skills"] | tojson(indent=2) }}
{% else %}
No additional skills are available.
{% endif %}
""")


TESTER_FINAL = Template(r"""# Test Report

Return the test results as a JSON object with the following structure:

{
  "summary": "Summary of the tests created for the current Gherkin scenario.",
  "files": [
    {
      "path": "Path relative to the project workspace.",
      "description": "Description of the test file and the behavior it verifies."
    }
  ],
  "notes": [
    "Testing details, execution results, coverage observations, and limitations."
  ]
}

Requirements:

- Include test files created or updated during the current task.
- Describe the behavior verified by each file.
- Report actual test execution results.
- Include relevant failures, uncovered behavior, and execution limitations in notes.
- Return valid JSON.
- Return only the completed JSON object.
""")
