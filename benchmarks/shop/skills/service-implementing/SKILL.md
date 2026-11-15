---
name: service-implementing
description: Implement application services that execute business logic and coordinate collaborators through their declared interfaces. Use when creating or modifying application-layer services, business rules, validation, orchestration, and application-level error handling.
---

# Service Implementing

## Purpose

Implement an application service that executes business logic and coordinates collaborators to achieve the task Goal.

## Inputs

Read and use:
- Task Goal, Participants, Sequence, and Gherkins.
- The complete target participant Interface, including Description, Steps, and Returns.
- Existing project code and established conventions.
- Relevant repository and collaborator interfaces.

## Responsibilities

- Implement the business rules and orchestration described by the specification.
- Validate input and business constraints before performing writes when required by the contract.
- Call collaborators through their declared interfaces.
- Assemble and return exactly the structure required by the target Interface.
- Raise the specified application/domain exceptions.
- Preserve exception causes when translating exceptions, if required by the contract.
- Keep transaction boundaries and operation ordering consistent with the Sequence.

## Boundaries

- Do not import or depend on FastAPI, HTTP request/response objects, or router modules.
- Do not depend on concrete database or repository implementations.
- Do not write SQL or manage database connections.
- Do not implement HTTP status-code mapping.
- Do not generate timestamps, identifiers, or other values unless the specification assigns that responsibility to this service.
- Do not add business rules that are absent from the specification.

## Implementation Rules

1. Inspect existing code before editing.
2. Follow the target Interface exactly.
3. Depend on narrow collaborator interfaces; declare a Protocol only when the contract or project structure requires it.
4. Keep methods focused on the responsibilities specified by the interface.
5. Avoid unnecessary helpers, classes, factories, builders, and abstractions.
6. Use the project's established typing, naming, and formatting conventions.
7. Do not silently swallow collaborator errors.
8. Do not broaden exception handling beyond what the contract requires.
9. Do not change unrelated files.

## Completion

Verify that:
- The implementation satisfies the Goal and Sequence.
- Inputs, outputs, side effects, and exceptions match the Interface.
- Business logic is independent of FastAPI and storage technology.
- No unspecified behavior or dependency has been introduced.