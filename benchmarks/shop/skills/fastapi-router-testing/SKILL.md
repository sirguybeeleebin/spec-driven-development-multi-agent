---
name: fastapi-router-testing
description: Test FastAPI router HTTP behavior, including route registration, request validation, service delegation, response serialization, and exception-to-HTTP mapping. Use when implementing or verifying tests for FastAPI endpoints and their HTTP contracts.
---

# FastAPI Router Testing

## Purpose

Test the HTTP behavior of FastAPI routers, including request validation, service delegation, response serialization, and exception-to-HTTP mapping.

## Inputs

Read and use:
- Task Goal, Participants, Sequence, and Gherkins.
- Router and service Interfaces.
- API requirements, including paths, methods, request and response schemas.
- Existing router implementation and test conventions.
- The project's FastAPI, Pydantic, and HTTP client versions.

## Testing Responsibilities

- Verify route registration, HTTP methods, and paths.
- Verify successful request and response behavior.
- Verify request validation and malformed input handling.
- Verify response structure and serialization.
- Verify service calls and their arguments.
- Verify application-exception mapping to HTTP status codes and error bodies.
- Verify relevant headers and query/path parameters.

## Test Design

1. Exercise the API through the project's supported HTTP test client.
2. Use the real router and application configuration relevant to the tested behavior.
3. Replace application services with mocks, stubs, or dependency overrides as appropriate.
4. Derive test cases from Gherkin scenarios and the HTTP contract.
5. Assert status codes and response bodies specified by the contract.
6. Verify service calls when delegation behavior is part of the scenario.
7. Test request validation separately from application-level validation where their behavior differs.
8. Test each declared exception mapping.
9. Keep test setup isolated and avoid shared mutable service mocks between tests.

## Boundaries

- Do not test database queries or repository implementation here.
- Do not mock FastAPI's request parsing or routing behavior.
- Do not hardcode status codes or error response formats without a contract.
- Do not assume every error response contains only a status field.
- Do not require a particular router factory signature or dependency-injection mechanism.
- Do not skip test execution unless the task or execution environment explicitly prohibits it.

## Execution

Run the relevant router tests using the project's test command. Inspect failures and correct the implementation or tests according to the API contract. Do not claim tests pass unless they were actually executed successfully.

## Completion

Verify that:
- Tests exercise the actual HTTP interface.
- Request validation and response serialization are covered.
- Service delegation is correct.
- Status codes and error bodies match the API contract.
- Tests are independent of real external infrastructure.