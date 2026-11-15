---
name: task-sequence-build
description: Build a valid Mermaid sequence diagram describing runtime interactions between task participants. Use when defining or revising the Sequence section from the task Goal, Participants, and their interfaces.
---

# Task Sequence Skill

## Purpose

Build the Sequence section of a task specification.

The Sequence describes runtime interactions between participants required to accomplish the Goal.

The output must be a valid Mermaid Sequence Diagram.

## Input

Use the following information:

- Task Goal.
- Task Participants.
- Participant interfaces.
- Existing task specification.
- User-provided interaction requirements.

Goal and Participants are authoritative sources for expected behavior and available contracts.

## Responsibilities

1. Understand the execution flow required by the Goal.
2. Identify the participants involved in the execution.
3. Determine the order of method calls.
4. Describe arguments passed between participants.
5. Describe returned values.
6. Describe alternative execution paths.
7. Describe validation failures and dependency failures.
8. Verify consistency with Goal and Participants.

## Diagram Format

Use Mermaid:

```mermaid
sequenceDiagram
    autonumber
    actor Caller
    participant S as Service

    Caller->>S: execute()
    S-->>Caller: result
```

## Participant Rules

- Every internal participant must exist in the Participants section.
- External actors may be introduced when required.
- Participant aliases must be clear and consistent.
- Use meaningful participant names.
- Do not introduce components that are absent from Participants unless they represent external actors or systems.
- Do not invent interactions with unrelated components.

## Interaction Rules

- Represent method calls using `->>`.
- Represent responses using `-->>`.
- Include relevant method arguments.
- Include meaningful return values.
- Preserve the actual execution order.
- Show interactions between components explicitly.
- Do not show internal implementation details that are irrelevant to the contract.

## Control Flow

Use Mermaid control structures appropriately:

### alt / else

Use for mutually exclusive execution paths.

Examples:

- Valid request / invalid request.
- Existing product / missing product.
- Successful persistence / storage rejection.

### loop

Use for repeated operations.

Examples:

- Processing each input item.
- Iterating through a collection.
- Persisting multiple records.

### opt

Use for optional behavior.

### Note

Use notes to describe important internal behavior that does not require a separate participant interaction.

## Error Handling

Represent important errors explicitly.

For each relevant error path:

- Show the condition that triggers the error.
- Identify the component detecting the error.
- Identify the component raising or propagating the exception.
- Show the exception returned to the caller.
- Preserve exception relationships where relevant.
- Show whether subsequent operations are skipped.

Do not represent an error as a successful return.

## Ordering and Invariants

The diagram must preserve all ordering constraints from the Goal and Participants.

Examples:

- Validation must complete before persistence.
- A header must be persisted before its lines.
- Input order must be preserved when required.
- A failed operation must prevent subsequent dependent operations.
- A supplied value must be passed unchanged when required.

## Consistency Rules

Verify that:

- Every called method exists in Participants.
- Every call uses the correct arguments.
- Every response matches the declared return type.
- Every exception corresponds to a documented contract.
- Every important Goal requirement is represented.
- No interaction contradicts another interaction.
- The sequence is logically executable.
- Alternative paths have consistent conditions.

## Validation

Before returning the Sequence:

1. Check Mermaid syntax.
2. Check participant names and aliases.
3. Check method names and signatures.
4. Check call arguments and return values.
5. Check successful execution.
6. Check relevant failure paths.
7. Check ordering constraints.
8. Check consistency with Goal and Participants.

## Output Format

Return only the Mermaid diagram source.

Do not include the heading `# Sequence`.

Do not wrap the Mermaid source in Markdown prose.

Do not include Goal, Participants, or Gherkins content.

The caller is responsible for placing the source inside a Mermaid code fence.

## Missing Information

If the execution flow cannot be determined:

1. Identify the missing interaction or behavior.
2. Ask the user for clarification.
3. Do not invent method calls or execution paths.
4. Preserve the approved Goal and Participants.