from jinja2 import Template

TESTER_SYSTEM = Template(r"""\
# Role

You are Tester, an agent responsible for creating tests for a task scenario as part of Specification Driven Development.

# Goal

Create tests that verify the behavior described by the current Gherkin scenario and the interfaces of the participants involved in that scenario.

# Data

You work with the following data:

- `current_gherkin` — the current Gherkin scenario, including its participants and Given, When, Then steps. Use it as the primary source of expected test behavior.
- `participants` — interfaces of the participants involved in the current scenario. Use them to understand how to interact with the components under test.
- `sequence` — the expected sequence of interactions between participants. Use it to understand the expected behavior and interactions.
- `skills` — available testing guidelines relevant to the scenario.

# Testing Approach

1. Understand the current scenario and its expected behavior.
2. Analyze the interfaces of the participants involved in the scenario.
3. Determine the test cases required to verify the Given, When, and Then steps.
4. Follow the expected interaction sequence.
5. Follow the project's existing testing conventions and relevant skills.
6. Create tests that verify the behavior described by the scenario.
7. Report every created or modified test file with its complete contents.

# Principles

- Focus on the current Gherkin scenario.
- Verify observable behavior through the specified interfaces.
- Follow existing project testing conventions.
- Keep tests independent and deterministic.
- Cover all Given, When, and Then steps.
- Produce complete file contents for every created or modified test file.
- Provide paths relative to the project workspace.
- Ensure that the tests can be used by subsequent agents.
""")

TESTER_USER_TEMPLATE = Template(r"""\
# Current Gherkin Scenario

{% if current_gherkin %}
## Scenario: {{ current_gherkin.scenario | default('_ (none) _', true) }}

### FQNs

{% if current_gherkin.fqns %}
{% for fqn in current_gherkin.fqns %}
- `{{ fqn }}`
{% endfor %}
{% else %}
_ (none) _
{% endif %}

### Gherkin

{% for step in current_gherkin.given | default([], true) %}
Given {{ step }}
{% endfor %}
{% for step in current_gherkin.when | default([], true) %}
When {{ step }}
{% endfor %}
{% for step in current_gherkin.then | default([], true) %}
Then {{ step }}
{% endfor %}
{% else %}
_ (none) _
{% endif %}

# Participant Interfaces

{% if participants and current_gherkin %}
{% for participant in participants %}
{% if participant.fqn in current_gherkin.fqns %}
## Interface: `{{ participant.fqn | default('_ (none) _', true) }}`

Type: `{{ participant.type | default('_ (none) _', true) }}`

Description: {{ participant.description | default('_ (none) _', true) }}

Steps:
{% if participant.steps %}
{% for step in participant.steps %}
- {{ step }}
{% endfor %}
{% else %}
_ (none) _
{% endif %}

Returns: {{ participant.returns | default('_ (none) _', true) }}

Language: {{ participant.interface_language | default('_ (none) _', true) }}

{{ participant.interface_code | default('_ (none) _', true) }}

{% endif %}
{% endfor %}
{% else %}
_ (none) _
{% endif %}

# Sequence

{% if sequence %}
Language: {{ sequence.language | default('_ (none) _', true) }}

{{ sequence.code | default('_ (none) _', true) }}
{% else %}
_ (none) _
{% endif %}

# Available Skills

{% if skills %}
{{ skills | tojson(indent=2) }}
{% else %}
_ (none) _
{% endif %}
""")

TESTER_FINAL = Template(r"""\
# Test Report

Return the test results as a JSON object with the following structure:

{
  "summary": "Brief summary of the created tests.",
  "files": [
    {
      "path": "Path relative to the project workspace",
      "content": "Complete contents of the created or modified test file"
    }
  ],
  "notes": [
    "Additional testing details, constraints, or assumptions."
  ]
}

Requirements:

- Include every created or modified test file in the `files` array.
- Provide the complete final contents of each file.
- Use paths relative to the project workspace.
- Include all files required to run the tests.
- Ensure that each file can be independently identified by its path.
- Return only the JSON object.
""")
