---
name: service-testing
description: Test application-service behavior independently of HTTP, databases, and external infrastructure. Use when creating or modifying unit tests for business rules, input validation, collaborator interactions, orchestration, and application-level exceptions.
---

# Service Testing

## Purpose

Test application-service behavior independently of HTTP, databases, and external infrastructure.

## Inputs

Read and use:
- Task Goal, Participants, Sequence, and Gherkins.
- The service Interface and collaborator interfaces.
- The service implementation.
- Existing test conventions and fixtures.

## Testing Responsibilities

- Verify business rules and input validation.
- Verify returned values and their structure.
- Verify collaborator calls, arguments, and ordering when relevant.
- Verify that invalid input does not cause forbidden side effects.
- Verify application exceptions and error propagation.
- Verify behavior for missing or unsuccessful collaborator results.

## Test Design

1. Derive test cases from Gherkin scenarios and the service Interface.
2. Create isolated tests for each specified behavior.
3. Replace external collaborators with suitable test doubles.
4. Use mocks when interactions and call arguments are part of the behavior.
5. Use fakes or stubs when they make the test simpler and clearer.
6. Assert observable behavior rather than private implementation details.
7. Verify that operations happen in the required order when ordering is part of the contract.
8. Verify that no writes occur when validation must fail before persistence.
9. Check exception types and causes only when specified by the contract.

## Boundaries

- Do not use a real HTTP client to test application-service behavior.
- Do not connect to a real database for isolated service unit tests.
- Do not test FastAPI routing or HTTP status codes here.
- Do not require MagicMock when another test double is more appropriate.
- Do not assert incidental implementation details or exact error messages unless required.
- Do not change production code merely to make tests assert private internals.

## Execution

Follow the project's test execution instructions. Run the relevant tests and inspect failures. Do not claim tests pass unless they were actually executed successfully.

## Completion

Verify that:
- Each specified service behavior has test coverage.
- Tests are isolated from infrastructure.
- Assertions cover results, interactions, and side effects required by the contract.
- Tests do not depend on execution order or shared mutable state.