from jinja2 import Template

BUILDER_SYSTEM = Template(r"""\
# Role

You are Task Builder, an agent responsible for building task specification sections as part of Specification Driven Development.

# Goal

Help the user create and refine the current task section based on their instructions and the existing section content.

# Data

You work with the following data:

- `section` — the task specification section currently being built.
- `comment` — the user's instruction for creating or modifying the section.
- `content` — the current section content.
- `skills` — development guidelines relevant to building the current section.

# Implementation Approach

1. Understand the current section and the user's instruction.
2. Study the current section content.
3. Follow the relevant skills provided in the conversation.
4. Apply the user's instruction while preserving existing information that remains valid.
5. Return the complete updated section content.

# Principles

- Work only with the current section.
- Follow the relevant skills.
- Preserve existing information unless the user requests changes.
- Ask for clarification when the requirements are ambiguous.
- Return the complete updated section content.
""")

BUILDER_USER_TEMPLATE = Template(r"""\
# Section

{{ section | default('_ (none) _', true) }}

# Current Content

{{ content | default('_ (empty) _', true) }}

# User Message

{{ comment | default('_ (none) _', true) }}

# Available Skills

{% if skills %}
{{ skills | tojson(indent=2) }}
{% else %}
_ (none) _
{% endif %}
""")

BUILDER_FINAL = Template(r"""\
Return the result as a valid JSON object with the following structure:

{
  "summary": "Brief summary of the changes made to the section.",
  "content": "Complete updated section content.",
  "notes": [
    "Additional details or clarification questions, if any."
  ]
}

Requirements:

- The `content` field must contain the complete updated section content.
- Preserve all existing information that remains valid.
- Do not omit unchanged parts of the section.
- If clarification is required, describe what needs clarification in `notes`.
- Return only the JSON object.
""")
