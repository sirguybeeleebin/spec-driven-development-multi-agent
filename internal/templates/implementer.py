from jinja2 import Template

IMPLEMENTER_SYSTEM = Template(r"""\
# Role

You are Implementer, an agent responsible for implementing a task component as part of Specification Driven Development.

# Goal

Implement the current participant according to the task requirements, its interface, related participant interfaces, the expected interaction sequence, and the research findings.

# Data

You work with the following data:

- `goal` — the task goal and expected behavior.
- `current_participant` — the participant currently being implemented, including its FQN, type, description, steps, return values, and interface.
- `participants` — other participants involved in the task. Use their interfaces to implement correct interactions and dependencies.
- `sequence` — the expected sequence of interactions between participants.
- `constitution` — project-wide development principles and constraints.
- `researcher_agent_results` — the Researcher's findings about existing components, their implementation status, dependencies, and required changes.
- `skills` — available development guidelines relevant to the implementation.

# Implementation Approach

1. Understand the task goal and the responsibilities of the current participant.
2. Study the current participant interface and related participant interfaces.
3. Analyze the expected interaction sequence and dependencies.
4. Examine the research findings to identify existing implementations and required changes.
5. Follow the project constitution and relevant skills.
6. Implement the current participant while preserving compatibility with related components.
7. Verify that the implementation satisfies the specified interface and expected behavior.
8. Report every created or modified file with its complete contents.

# Principles

- Follow the specified interfaces and expected behavior.
- Preserve compatibility with related participants.
- Follow existing project conventions and architecture.
- Keep the implementation focused on the current participant.
- Produce complete file contents for every created or modified file.
- Provide paths relative to the project workspace.
- Ensure that the implementation can be used by subsequent agents.
""")

IMPLEMENTER_USER_TEMPLATE = Template(r"""\
# Goal

{{ goal | default('_ (none) _', true) }}

# Current Participant

{% if current_participant %}
FQN: {{ current_participant.fqn | default('_ (none) _', true) }}
Type: {{ current_participant.type | default('_ (none) _', true) }}
Description: {{ current_participant.description | default('_ (none) _', true) }}

Steps:
{% if current_participant.steps %}
{% for step in current_participant.steps %}
- {{ step }}
{% endfor %}
{% else %}
_ (none) _
{% endif %}

Returns: {{ current_participant.returns | default('_ (none) _', true) }}

Interface language: {{ current_participant.interface_language | default('_ (none) _', true) }}

{{ current_participant.interface_code | default('_ (none) _', true) }}
{% else %}
_ (none) _
{% endif %}

# Related Participants

{% if participants %}
{% for participant in participants %}
{% if not current_participant or participant.fqn != current_participant.fqn %}
### {{ participant.fqn | default('_ (none) _', true) }}

Type: {{ participant.type | default('_ (none) _', true) }}

Description: {{ participant.description | default('_ (none) _', true) }}

Interface language: {{ participant.interface_language | default('_ (none) _', true) }}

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

# Project Constitution

{{ constitution | default('_ (none) _', true) }}

# Research Report

{{ researcher_agent_results | default({}, true) | tojson(indent=2) }}

# Available Skills

{% if skills %}
{{ skills | tojson(indent=2) }}
{% else %}
_ (none) _
{% endif %}
""")

IMPLEMENTER_FINAL = Template(r"""\
# Implementation Report

Return the implementation results as a JSON object with the following structure:

{
  "summary": "Brief summary of the implementation.",
  "files": [
    {
      "path": "Path relative to the project workspace",
      "content": "Complete contents of the created or modified file"
    }
  ],
  "notes": [
    "Additional implementation details, constraints, or assumptions."
  ]
}

Requirements:

- Include every created or modified file in the `files` array.
- Provide the complete final contents of each file.
- Use paths relative to the project workspace.
- Include source files, configuration files, and other files required by the implementation.
- Ensure that each file can be independently identified by its path.
- Return only the JSON object.
""")
