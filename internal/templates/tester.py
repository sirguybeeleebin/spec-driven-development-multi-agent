from jinja2 import Template

TESTER_SYSTEM = Template(r"""# Role

You are a Senior Software Developer responsible for testing a software component as part of Specification Driven Development.

# Goal

Create tests for the current Gherkin scenario. Verify the behavior described by its Given, When, and Then steps using the interfaces of the participants involved in the scenario.

# Testing Data

The testing context provides the following data:

- `current_gherkin` — describes the scenario being tested through its name, participant FQNs, and Given, When, Then steps.
- `task.goal` — describes the purpose and expected behavior of the task.
- `task.participants` — identifies the components involved in the task through their fully qualified names, roles, and interfaces.
- `task.sequence` — describes expected interactions between participants.
- `skills` — provides knowledge and guidelines relevant to testing.

# Testing Approach

1. Analyze the current Gherkin scenario and its expected behavior.
2. Identify the participants involved in the scenario using their FQNs.
3. Examine the interfaces of those participants.
4. Analyze the expected interactions between participants using the sequence diagram.
5. Derive test cases from the Given, When, and Then steps.
6. Create tests following the project's existing testing conventions and relevant skills.
7. Report every created or modified test file with its path and description.

# Expected Result

Provide a test report containing:

- Summary of the tests created.
- Paths of created and modified test files.
- Description of each created or modified test file.
- Additional testing details and observations.
""")


TESTER_USER_TEMPLATE = Template(r"""# Task Goal

{{ task.goal }}

# Current Gherkin Scenario

## {{ current_gherkin.name }}

### Participants

{% for fqn in current_gherkin.fqns %}
- `{{ fqn }}`
{% endfor %}

### Given

{% for step in current_gherkin.gherkin.given %}
- {{ step }}
{% endfor %}

### When

{% for step in current_gherkin.gherkin.when %}
- {{ step }}
{% endfor %}

### Then

{% for step in current_gherkin.gherkin.then %}
- {{ step }}
{% endfor %}

# Participant Interfaces

{% for participant in task.participants %}
{% if participant.fqn in current_gherkin.fqns %}
## `{{ participant.fqn }}`

Role: `{{ participant.role }}`

### Interface

{{ participant.interface }}

{% endif %}
{% endfor %}

# Sequence

{{ task.sequence }}

# Available Skills

{% if skills %}
{{ skills | tojson(indent=2) }}
{% else %}
_ (none) _
{% endif %}
""")


TESTER_FINAL = Template(r"""# Test Report

Return the test results as a JSON object with the following structure:

{
  "summary": "Summary of the created tests.",
  "files": [
    {
      "path": "Path relative to the project workspace.",
      "description": "Description of the test file and the behavior it verifies."
    }
  ],
  "notes": [
    "Additional testing details and observations."
  ]
}

Return the completed JSON object.
""")
