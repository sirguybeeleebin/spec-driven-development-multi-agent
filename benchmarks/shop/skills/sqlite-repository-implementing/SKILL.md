---
name: sqlite-repository-implementing
description: Implement persistence adapters that fulfill repository interfaces using the storage technology required by the task. Use when implementing database access, queries, persistence operations, data mapping, or repository-level resource and transaction management.
---

# Repository Implementing

## Purpose

Implement a persistence adapter that fulfills a repository contract using the storage technology required by the task.

## Inputs

Read and use:
- Task Goal, Participants, Sequence, and Gherkins.
- The repository target Interface and all related collaborator interfaces.
- Database schema and migrations relevant to the task.
- Existing repository implementations and project conventions.
- The selected database library and its established usage in the project.

## Responsibilities

- Implement the declared repository operations.
- Translate between storage records and the data structures required by the Interface.
- Execute queries and persistence operations.
- Respect the required ordering and atomicity of database operations.
- Handle database resources according to the project's connection/session lifecycle.
- Raise or translate persistence exceptions only as specified by the contract.

## Boundaries

- Do not implement business rules belonging to application services.
- Do not depend on FastAPI, routers, HTTP objects, or Pydantic request models.
- Do not decide application-level validation rules.
- Do not create or modify schema unless the task explicitly includes migrations or schema changes.
- Do not change the repository Interface to simplify its implementation.

## Implementation Rules

1. Inspect the schema, migrations, existing repositories, and database setup before editing.
2. Implement only the operations required by the Interface.
3. Use parameterized queries; never interpolate untrusted values into SQL.
4. Preserve the specified data types and returned field names.
5. Handle missing records consistently with the declared return contract.
6. Use transactions where required by the operation's atomicity.
7. Do not commit, roll back, or close externally managed resources unless ownership is assigned to the repository.
8. Keep SQL and storage-specific mapping inside the persistence layer.
9. Avoid unnecessary abstractions and unrelated changes.

## Completion

Verify that:
- Every declared operation is implemented.
- Queries match the actual schema.
- Returned data matches the Interface.
- Resource and transaction ownership are respected.
- Storage errors are handled according to the contract.