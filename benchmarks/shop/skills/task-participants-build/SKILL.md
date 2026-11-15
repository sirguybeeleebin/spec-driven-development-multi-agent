---
name: task-participants-build
description: Build the Participants section of a task specification by identifying required components, assigning roles, and defining complete interfaces and dependencies. Use when creating or revising task participants and their contracts.
---

# Task Participants Skill

## Purpose

Build the Participants section of a task specification.

The Participants section identifies components involved in implementing the task and defines their responsibilities and interfaces.

Every participant represents one complete class or interface, not an individual method.

## Input

Use the following information:

- Task Goal.
- Existing task specification.
- Project source code, when available.
- Existing project architecture and conventions.
- User-provided component and interface requirements.

The Goal is the authoritative source of required behavior.

Existing source code and project documentation are authoritative sources for existing components and their contracts.

Do not invent missing requirements or assume that components exist without evidence.

## Responsibilities

1. Identify components required to accomplish the Goal.
2. Identify components that must be created or modified.
3. Identify existing dependencies.
4. Assign a role to every participant.
5. Define complete interfaces.
6. Specify relevant public methods and their contracts.
7. Define exception contracts and inheritance relationships when required.
8. Verify relationships between participants.
9. Verify consistency with the Goal and existing project architecture.

## Participant Roles

### target

A component that must be created or modified to accomplish the task.

Examples:

- Application services.
- Repository implementations.
- HTTP routers.
- Application exceptions.
- Application-level interfaces introduced by the task.

### related

An existing component required for interaction with target components but not itself an implementation target.

Examples:

- Existing repository interfaces.
- Existing services used by another component.
- Existing infrastructure interfaces.
- Existing external adapters.

## Participant Selection Rules

- Include all components necessary to implement the Goal.
- Do not include unrelated components.
- Do not duplicate participants.
- Represent one complete class or interface as one participant.
- Do not create separate participants for individual methods.
- Include dependencies required by target components.
- Prefer existing project contracts when available.
- Do not invent existing project components.
- Include application exceptions when their types, behavior, or inheritance are part of the task contract.
- Include Protocols when they define dependencies required by target components.
- Keep dependency interfaces narrow and limited to operations required by the Goal.
- Do not include concrete infrastructure implementations when the task only depends on their interfaces.
- Do not include framework or standard-library classes as participants unless their behavior is explicitly part of the task contract.
- Do not include every class discovered in the project; include only components relevant to accomplishing the Goal.

## Participant Structure

Every participant must contain:

### Name

Component name.

### FQN

Fully qualified name in the format:

package.module::ComponentName

### Role

Either `target` or `related`.

### Interface

Complete interface description.

## Interface Rules

Every interface must contain:

### Description

Describe the component's responsibility and boundaries.

The description must explain what the component is responsible for, not how it is implemented.

### Methods

Include public methods relevant to the task.

Include the constructor when its arguments define required dependencies or initialization behavior.

Every method must contain:

- Method signature.
- Argument names and types.
- Return type.
- Description.
- Steps.
- Returns.

Use explicit type annotations.

Preserve the method signatures and types explicitly supplied by the user or established by existing contracts.

Do not add methods solely because they might be useful.

### Steps

Describe expected behavior in execution order.

Steps must:

- Be concrete and unambiguous.
- Describe observable responsibilities.
- Identify interactions with other participants.
- Describe relevant validation.
- Describe relevant error conditions.
- Preserve ordering constraints.
- Specify important side effects.
- Identify values that must be passed unchanged.
- Describe behavior required by the Goal without prescribing unnecessary implementation details.

### Returns

Specify:

- Return type.
- Mapping structure, when applicable.
- Required keys and value types.
- Important values and invariants.
- Whether the method returns `None`.
- Possible `None` outcomes.
- Exceptions raised or propagated when they are part of the contract.

For mapping results, specify the exact required keys when the Goal requires an exact structure.

For exceptions, specify their types and inheritance relationships when relevant.

## Interface Design Rules

- Use explicit type annotations.
- Use narrow interfaces.
- Avoid unrelated functionality.
- Keep method responsibilities focused.
- Define only behavior required by the task.
- Do not prescribe unnecessary implementation details.
- Keep signatures consistent across interacting components.
- Preserve explicitly supplied signatures and types.
- Document exceptions when they are part of the contract.
- Do not invent methods or dependencies without justification.
- Use `Protocol` for dependency contracts when required by the architecture.
- Do not define a concrete implementation for a dependency that should be represented by an interface.
- Describe repository operations in terms of their observable input and output contracts.
- Describe service operations in terms of business behavior and collaborator interactions.
- Describe router operations in terms of their HTTP contract.
- Do not put implementation details from another architectural layer into an interface.
- Do not duplicate the same method contract across unrelated participants.

## Exception Rules

When exceptions are part of the task contract:

- Represent each relevant exception class as a separate participant.
- Use the exception class FQN.
- Define the exception's inheritance relationship through its interface declaration.
- Describe the condition under which the exception is raised.
- Identify which participant raises the exception.
- Distinguish validation errors from storage or infrastructure errors when required.
- Specify exception translation and cause preservation when required by the Goal.
- Do not introduce exception classes that are not justified by the requirements.

## Dependency Rules

For every dependency used by a target component:

1. Identify the required operations.
2. Find an existing interface in the project when available.
3. Reuse its exact FQN and method signatures.
4. If the task requires a new dependency contract, define the narrowest interface that supports the required interactions.
5. Include the dependency as a participant.
6. Describe the dependency's role and method behavior.
7. Verify that the target component uses only operations declared by that interface.

Do not expose concrete repository or infrastructure implementations when the target component only requires a contract.

## Consistency Rules

Verify that:

- Every target component supports the Goal.
- Every required dependency is represented.
- Every referenced participant exists.
- Every referenced method exists in its interface.
- Method arguments match expected calls.
- Return types match expected usage.
- Exception relationships are consistent.
- FQNs are unique and unambiguous.
- Constructors accept the dependencies required by the component.
- Dependency interfaces expose all required operations and no unrelated operations.
- Interface contracts do not contradict one another.
- Every declared behavior is supported by the Goal or existing project contracts.

## Validation

Before returning the Participants section:

1. Check that all required components are represented.
2. Check that each participant has the correct role.
3. Check that every FQN is valid and unambiguous.
4. Check that each interface describes one complete component.
5. Check that all relevant public methods are included.
6. Check that signatures and type annotations are explicit.
7. Check that method Steps describe behavior in execution order.
8. Check that Returns describe the complete return contract.
9. Check that exceptions and inheritance relationships are consistent.
10. Check that dependency contracts are narrow.
11. Check that participant interactions are possible using the declared interfaces.
12. Check that no requirements have been invented.

## Output Format

Return only the content of the Participants section.

Do not include the heading `# Participants`.

Use this structure for every participant:

## ComponentName

### FQN

package.module::ComponentName

### Role

target

### Interface

```python
class ComponentName:
    """Description:
    Component responsibility.
    """

    def execute(self, value: str) -> dict:
        """Description:
        Execute the required operation.

        Steps:
        - Receive the input value.
        - Perform the required operation.
        - Return the result.

        Returns:
        A mapping containing the required result.
        """
        ...
```

For a Protocol participant, use its actual interface declaration:

```python
class Repository(Protocol):
    """Description:
    Contract for retrieving records.
    """

    def get(self, record_id: str) -> dict | None:
        """Description:
        Retrieve a record by its identifier.

        Steps:
        - Receive the record identifier.
        - Retrieve the matching record.

        Returns:
        A record mapping or None when no matching record exists.
        """
        ...
```

For an exception participant, describe its responsibility and inheritance:

```python
class ValidationError(ApplicationError):
    """Description:
    Exception raised when application-level validation fails.
    """

    pass
```

Every participant must have its own FQN, role, and complete interface.

Do not include Goal, Sequence, or Gherkins content.

## Missing Information

If an interface or dependency cannot be determined:

1. Identify the missing information.
2. Ask the user for clarification.
3. Do not invent contracts.
4. Preserve approved participants and interfaces.
5. Do not silently change existing approved signatures, types, or responsibilities.