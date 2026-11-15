---
name: task-gherkin-build
description: Build exactly one independently verifiable Gherkin scenario for a task specification. Use when defining or extending acceptance criteria based on the task Goal, Participants, Sequence, and existing scenarios.
---

# Gherkin Skill

## Purpose

Build one Gherkin scenario for a task specification.

Each invocation must produce exactly one independently verifiable scenario.

## Input

Use the following information:

- Task Goal.
- Task Participants.
- Participant interfaces.
- Task Sequence.
- Existing Gherkin scenarios, when available.
- User-provided acceptance criteria.

Use Goal as the source of required behavior.

Use Participants to identify relevant components, methods, and contracts.

Use Sequence to understand execution flow and interactions.

Use existing scenarios to avoid duplication.

## Responsibilities

1. Identify one behavior that must be verified.
2. Determine the preconditions required for that behavior.
3. Determine the action that triggers the behavior.
4. Determine the expected observable outcome.
5. Identify relevant participant FQNs.
6. Check consistency with Goal, Participants, and Sequence.
7. Ensure the scenario is independently executable and verifiable.

## Scenario Selection Rules

- Generate exactly one scenario.
- Verify one coherent behavior.
- Prefer the specific behavior requested by the user.
- If no behavior is explicitly requested, select one uncovered requirement from Goal.
- Do not combine unrelated behaviors into one scenario.
- Do not generate multiple scenarios.
- Do not duplicate an existing scenario.
- Do not introduce requirements absent from Goal.
- Include failure behavior only when it is part of the requirements.

## Scenario Structure

Every scenario must contain exactly these sections:

### Scenario

A concise descriptive name that identifies the behavior being verified.

Use the format:

Scenario: descriptive behavior

### FQNs

List the fully qualified names of the components or methods relevant to the scenario.

Use the format:

package.module::ComponentName.method_name

Rules:

- Every FQN must correspond to a participant in Participants.
- Use the exact participant FQN.
- Append a method name when the scenario verifies a specific method.
- Include exception classes when their behavior or hierarchy is verified.
- Do not include unrelated participants.

### Gherkin

Describe the scenario using Given, When, Then, and And steps.

#### Given

Describe the initial state and all required preconditions.

Examples:

- Existing records.
- Empty storage.
- Configured dependencies.
- Required input data.
- Dependency behavior.

#### When

Describe one concrete action that triggers the behavior.

#### Then

Describe observable and verifiable expected outcomes.

Examples:

- Returned values.
- Returned mapping structure.
- Persisted data.
- Raised exceptions.
- Unchanged storage.
- Required interactions or absence of interactions.

#### And

Use And to extend the preceding Given, When, or Then condition.

## Scenario Design Rules

- Use concrete values instead of vague descriptions.
- Describe observable behavior, not implementation details.
- Avoid testing private methods or internal algorithms.
- Do not assume unspecified behavior.
- Preserve exact values and constraints from the specification.
- Include only preconditions necessary for the scenario.
- Ensure the scenario can be translated into an independent test.
- Do not assert implementation details unless explicitly required by the contract.

## Consistency Rules

Verify that:

- The scenario verifies a requirement from Goal.
- Every FQN exists in Participants.
- Every referenced method exists in its interface.
- Preconditions are sufficient to execute the scenario.
- When describes a concrete action.
- Then describes observable outcomes.
- Expected outcomes agree with interface contracts.
- Interactions agree with Sequence.
- The scenario does not duplicate an existing scenario.
- The output contains exactly one scenario.

## Output Format

Return only one scenario using this structure:

## Scenario: descriptive scenario name

### FQNs

- package.module::ComponentName.method_name
- package.module::ExceptionName

### Gherkin

```gherkin
Given the initial state
And the required preconditions
When the operation is performed
Then the expected outcome is observed
And the additional expected outcome is observed