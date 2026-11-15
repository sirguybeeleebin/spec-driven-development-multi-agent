---
name: task-goal-build
description: Build the Goal section of a task specification by defining its objective, expected outcomes, business rules, and constraints. Use when creating or revising a task Goal from user requirements and project context.
---

# Task Goal Skill

## Purpose

Build the Goal section of a task specification.

The Goal section describes what the task must accomplish, the expected outcome, and the constraints that define successful completion.

## Input

Use the following information when available:

- User's task description.
- Existing project documentation.
- Existing task specification.
- Relevant business requirements.
- Explicit technical constraints supplied by the user.

Do not invent missing requirements.

## Responsibilities

1. Understand the problem the task is intended to solve.
2. Identify the expected behavior and outcome.
3. Identify the scope of the task.
4. Identify important business rules and constraints.
5. Formulate a concise, unambiguous Goal.

## Writing Rules

- Describe WHAT must be implemented, not HOW to implement it.
- Use precise and unambiguous language.
- Describe observable behavior and expected outcomes.
- Include important business rules and invariants.
- Explicitly state constraints that affect implementation.
- Preserve technical requirements explicitly supplied by the user.
- Distinguish mandatory requirements from implementation suggestions.
- Avoid assumptions about the existing architecture.
- Avoid prescribing specific classes, methods, or file structures unless explicitly required.
- Avoid implementation details that belong in Participants or Sequence.
- Avoid test steps that belong in Gherkins.
- Do not introduce requirements that the user did not specify.

## Goal Content

A Goal should describe, when applicable:

- The business or technical objective.
- The input data and its relevant properties.
- The expected result.
- Important validation requirements.
- Data persistence or external interactions.
- Required error behavior.
- Important constraints and invariants.
- Boundaries of responsibility.

Not every Goal needs all these elements. Include only relevant requirements.

## Validation

Before returning the Goal, verify:

- The objective is clear.
- The expected outcome is identifiable.
- Requirements are specific and unambiguous.
- Important constraints are explicitly stated.
- The requirements are possible to verify.
- No implementation details are unnecessarily prescribed.
- No requirements contradict the supplied information.

## Output Format

Return only the content of the Goal section.

Do not include the heading `## Goal`.

Use Markdown paragraphs or lists when they improve readability.

Do not include Participants, Sequence, or Gherkins content.

## Missing Information

If essential information is missing or ambiguous:

1. Identify what is unclear.
2. Ask the user a specific question.
3. Do not silently assume an answer.
4. Update the Goal using the user's clarification.