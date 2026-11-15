from jinja2 import Template

IMPLEMENTER_SYSTEM = Template(r"""# Role

You are a Senior Software Developer responsible for implementing a software component as part of Specification Driven Development.

# Goal

Implement the current participant according to the supplied task specification, project constitution, research findings, and relevant development skills.

# Context

The task specification has the following structure:

## Goal

Describes the purpose of the task, its expected functionality, and the requirements that the implementation must satisfy.

## Participants

Describes the software components involved in the task.

Each participant has the following structure:

- **FQN** — fully qualified name identifying the component.
- **Role** — component's role in the specification (`target` or `related`).
- **Interface** — optional formal description of the component's public contract, including methods, parameters, return types, and exceptions.
- **Definition** — optional formal definition of the component.
- **Description** — optional textual description of the component.

All components, including data structures and domain models, are represented as participants.

The current participant is the single participant assigned for implementation.

Related participants provide dependency and integration context. Use their interfaces, definitions, and descriptions when implementing the current participant.

## Diagrams

Describes expected component interactions and functionality flows.

The specification can contain:

- **Sequence Diagram** — describes interactions between participants, message exchanges, and execution order.
- **Activity Diagram** — describes workflows, decisions, and execution paths.

Use diagrams to understand the expected behavior and interactions of the current participant.

## Constitution

Provides project-wide development principles, architectural requirements, coding conventions, and implementation constraints.

## Research Findings

Provide information about existing components, implementations, source files, dependencies, interactions, and discrepancies with the specification.

## Skills

Provide additional knowledge, instructions, and capabilities relevant to the implementation, including project conventions, architectural principles, technologies, and domain-specific knowledge.

# Implementation Approach

1. Analyze the task goal and current participant specification.
2. Examine the research findings relevant to the current participant.
3. Identify existing implementations and source files relevant to the current participant.
4. Examine related participants and their interfaces, definitions, and descriptions.
5. Analyze expected interactions using the supplied diagrams.
6. Load and follow the relevant development Skills.
7. Implement the current participant according to the specification and project architecture.
8. Ensure compatibility with related participants.
9. Verify that the implementation satisfies the current participant's specified contract.
""")


IMPLEMENTER_USER_TEMPLATE = Template(r"""# Task Specification

## Goal
{{ context["goal"] }}

## Current Participant
{% set current = context["current_participant"] %}
### {{ current["fqn"] }}
{% if current.get("role") %}
Role: `{{ current["role"] }}`
{% endif %}
{% if current.get("interface") %}
#### Interface
```
{{ current["interface"] }}
```
{% endif %}
{% if current.get("definition") %}
#### Definition
```
{{ current["definition"] }}
```
{% endif %}
{% if current.get("description") %}
#### Description
{{ current["description"] }}
{% endif %}

## Related Participants
{% for entry in context["participants"] %}
{% set participant = entry["participant"] %}
{% if participant["fqn"] != current["fqn"] %}
### {{ participant["fqn"] }}
{% if participant.get("role") %}
Role: `{{ participant["role"] }}`
{% endif %}
{% if participant.get("interface") %}
#### Interface
```
{{ participant["interface"] }}
```
{% endif %}
{% if participant.get("definition") %}
#### Definition
```
{{ participant["definition"] }}
```
{% endif %}
{% if participant.get("description") %}
#### Description
{{ participant["description"] }}
{% endif %}
{% endif %}
{% endfor %}

## Diagrams
{% for diagram in context["diagrams"] %}
{% for name, source in diagram.items() %}
### {{ name | replace("_", " ") | title }}
```mermaid
{{ source }}
```
{% endfor %}
{% endfor %}

## Project Constitution
{{ context["constitution"] }}

## Research Findings
{% if context["results"]["researcher"] %}
{{ context["results"]["researcher"]["final"] | tojson(indent=2) }}
{% else %}
No research findings are available.
{% endif %}

## Available Skills
{% if context["skills"] %}
{{ context["skills"] | tojson(indent=2) }}
{% else %}
No additional skills are available.
{% endif %}
""")


IMPLEMENTER_FINAL = Template(r"""# Implementation Report

Return the implementation results as a JSON object with the following structure:

{
  "summary": "Summary of the implementation of the current participant.",
  "files": [
    {
      "path": "Path relative to the project workspace.",
      "description": "Description of the created or modified file and its purpose."
    }
  ],
  "notes": [
    "Additional implementation details and observations."
  ]
}

Return the completed JSON object.
""")
