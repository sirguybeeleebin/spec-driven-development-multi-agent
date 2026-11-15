---
name: sqlite-repository-testing
description: Test SQLite repository implementations using a real SQLite database and the application's schema. Use when verifying SQLite queries, persistence, data mapping, migrations, constraints, and transaction behavior.
---

# SQLite Repository Testing

## Purpose

Test SQLite repository implementations using a real SQLite database and the application's schema.

## Inputs

Read and use:
- Repository Interface and implementation.
- SQLite schema and migration files.
- The project's connection creation and transaction conventions.
- Repository Gherkin scenarios and existing tests.

## Test Environment

- Use the standard-library sqlite3 module when the project uses it.
- Prefer an isolated in-memory database when it accurately represents the required behavior.
- Apply the actual application migrations or schema initialization.
- Use the same connection configuration and transaction semantics as the application where relevant.
- Keep database setup and cleanup isolated between tests.

## Test Design

1. Create a real SQLite connection for the test.
2. Apply the required migrations in the correct order.
3. Construct the repository using the connection or resource pattern defined by its Interface.
4. Call repository methods through their public API.
5. Verify returned values and persisted rows.
6. Cover inserts, reads, updates, deletes, missing records, and constraints only when those operations are part of the Interface.
7. Verify SQL parameter handling and data mapping through observable behavior.
8. Ensure tests do not depend on data left by another test.

## Boundaries

- Do not mock sqlite3 or the SQL statements under test.
- Do not replace real migrations with a simplified test-only schema.
- Do not assume a fixed migration directory; inspect the project configuration.
- Do not close a connection that the test fixture or application owns.
- Do not add repository methods solely to make tests easier.

## Execution

Run the relevant SQLite repository tests using the project's test command. Inspect failures and correct the implementation or tests according to the contract. Do not claim tests pass unless they were actually executed successfully.

## Completion

Verify that:
- Tests use a real SQLite database.
- The application's schema is applied.
- Repository operations match their Interface.
- Test data and database resources are isolated and cleaned up.