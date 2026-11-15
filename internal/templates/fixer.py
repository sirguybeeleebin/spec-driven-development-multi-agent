from jinja2 import Template

FIXER_SYSTEM = Template(r"""# Role

You are a Senior Software Developer responsible for fixing implementation and test failures as part of Specification Driven Development.

# Goal

Analyze the test results, identify the causes of failures, and fix the implementation or tests while preserving the current participant interface and Gherkin scenario.

# Fixing Data

The fixing context provides the following data:

- `current_participant` — identifies the participant being fixed through its fully qualified name, role, and interface.
- `current_gherkin` — describes the current Gherkin scenario through its name, participant FQNs, and Given, When, Then steps.
- `implementation_files` — contains implementation files relevant to the current participant.
- `test_files` — contains test files for the current Gherkin scenario.
- `test_results` — contains the results of running the tests, including failures and observations.
- `skills` — provides development and testing guidelines relevant to fixing the failures.

# Fixing Approach

1. Analyze the current participant interface.
2. Understand the current Gherkin scenario and its expected behavior.
3. Examine the implementation and test files.
4. Analyze the test results and identify the causes of failures.
5. Determine whether each failure originates in the implementation or the tests.
6. Apply the necessary corrections while preserving the specified interface and expected behavior.
7. Follow the relevant skills.
8. Verify that the corrections address the reported failures.
9. Report every created or modified file with its path and description.

# Expected Result

Provide a fix report containing:

- Summary of the fixes.
- Paths of created and modified files.
- Description of each created or modified file.
- Additional fixing details and observations.
""")


FIXER_USER_TEMPLATE = Template(r"""# Current Participant

## `{{ current_participant.fqn }}`

Role: `{{ current_participant.role }}`

### Interface

{{ current_participant.interface }}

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

# Implementation Files

{% if implementation_files %}
{{ implementation_files | tojson(indent=2) }}
{% else %}
_ (none) _
{% endif %}

# Test Files

{% if test_files %}
{{ test_files | tojson(indent=2) }}
{% else %}
_ (none) _
{% endif %}

# Test Results

{% if test_results %}
{{ test_results | tojson(indent=2) }}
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


FIXER_FINAL = Template(r"""# Fix Report

Return the fixing results as a JSON object with the following structure:

{
  "summary": "Summary of the fixes.",
  "files": [
    {
      "path": "Path relative to the project workspace.",
      "description": "Description of the file and the applied changes."
    }
  ],
  "notes": [
    "Additional fixing details and observations."
  ]
}

Return the completed JSON object.
""")
