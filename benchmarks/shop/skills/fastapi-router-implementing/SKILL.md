---
name: fastapi-router-implementing
description: Implement FastAPI routers as HTTP adapters between API contracts and application services. Use when creating or modifying endpoints, request and response schemas, HTTP validation, serialization, and application-exception mapping.
---

# FastAPI Router

## Purpose

Implement an HTTP adapter using FastAPI. The router exposes application functionality over HTTP and translates between the HTTP contract and application-service interfaces.

## Inputs

Read and use:
- Task Goal, Participants, Sequence, and Gherkins.
- The router target Interface and API requirements.
- The service Interface used by the router.
- Existing routes, schemas, error conventions, and project structure.
- The project's FastAPI and Pydantic versions.

## Responsibilities

- Define the required HTTP routes, methods, paths, and parameters.
- Validate and deserialize incoming HTTP data.
- Call the appropriate application-service operation.
- Serialize service results into the required response representation.
- Return the specified HTTP status codes and headers.
- Translate declared application exceptions into the HTTP error contract.
- Preserve the API contract for successful and unsuccessful requests.

## Boundaries

- Do not implement business logic in route handlers.
- Do not access repositories or databases directly.
- Do not duplicate service-level validation.
- Do not create concrete service or repository instances inside route handlers.
- Do not invent endpoints, response fields, status codes, or error formats.
- Do not add authentication, authorization, or middleware unless required by the task or existing project.

## Implementation Rules

1. Inspect existing routers and application conventions before editing.
2. Follow the specified HTTP method, path, request, and response contracts exactly.
3. Use Pydantic models for request and response validation when appropriate to the API contract.
4. Keep HTTP-specific concerns in the router layer.
5. Delegate business operations to the application service.
6. Map only declared exceptions and preserve the specified error response format.
7. Do not catch all exceptions merely to return a generic client error.
8. Use the project's established dependency-injection and router-construction patterns.
9. Avoid unnecessary abstractions and unrelated changes.

## Completion

Verify that:
- Routes match the API contract.
- Request validation and response serialization work.
- Service calls use the correct arguments.
- HTTP status codes and error bodies match the specification.
- The router has no direct persistence or business-logic responsibilities.