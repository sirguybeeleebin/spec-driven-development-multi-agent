---
name: fastapi-app-assembly
description: Assemble a runnable FastAPI application by wiring concrete repositories, application services, and HTTP routers. Use when creating or configuring the application entry point, dependency composition, or resource lifecycle.
---

# FastAPI Application Assembly

## Purpose

Assemble a runnable FastAPI application by connecting concrete infrastructure implementations, application services, and HTTP routers.

## Inputs

Read and use:
- Task Goal, Participants, Sequence, and Gherkins.
- Application entry-point and assembly requirements.
- Interfaces of services, repositories, and routers being connected.
- Existing application setup, configuration, and lifecycle conventions.
- Database and external-resource initialization requirements.

## Responsibilities

- Construct concrete infrastructure dependencies.
- Construct application services with their required collaborators.
- Construct or include routers.
- Create and configure the FastAPI application.
- Configure dependency wiring and resource lifecycle.
- Initialize and release resources according to their ownership.
- Apply required application-level configuration.

## Boundaries

- Do not implement business rules.
- Do not implement repository queries.
- Do not put endpoint behavior in the application entry point.
- Do not duplicate router or service responsibilities.
- Do not introduce a dependency-injection framework unless the project requires one.
- Do not create configuration values or lifecycle behavior not required by the task.

## Implementation Rules

1. Inspect the existing entry point and project startup conventions.
2. Identify which component owns each dependency and resource.
3. Construct concrete repositories and infrastructure adapters at the composition boundary.
4. Inject those dependencies into application services.
5. Connect services to routers using the project's established pattern.
6. Register routers and required middleware with the FastAPI application.
7. Respect startup, shutdown, and resource cleanup requirements.
8. Keep configuration externalized according to existing project conventions.
9. Avoid unnecessary factories, containers, registries, and global mutable state.

## Completion

Verify that:
- The application can be constructed and started.
- Required routers are registered.
- Dependencies are connected to the correct interfaces.
- Resources are initialized and released correctly.
- No business or persistence logic has leaked into the composition root.