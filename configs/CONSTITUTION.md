# Project Constitution

## Technology Stack

- Python 3.12 or newer.
- Use modern Python language features and standard library APIs.
- Use `uv` for dependency and environment management.
- Use `pytest` for testing.
- Use `ruff` for linting and formatting.
- Use Pydantic for data validation and structured configuration where appropriate.

## Type Hints

- Add type hints to all function and method parameters.
- Add return type annotations to all functions and methods.
- Use precise types instead of `Any` whenever possible.
- Use `Protocol` only when structural typing is actually required.
- Prefer built-in collection types: `list`, `dict`, `set`, and `tuple`.
- Use `X | None` for optional values.
- Do not add redundant type abstractions or annotations that do not improve clarity.

## Commenting

- Write code that is self-explanatory.
- Comments should explain **why**, not repeat what the code does.
- Do not add comments that merely restate function names, variable names, or implementation details.
- Avoid unnecessary docstrings.
- Add docstrings to public APIs when they clarify intended usage or non-obvious behavior.
- Keep comments concise and accurate.
- Update or remove comments when the implementation changes.

## Debug Printing

- Do not leave debugging output in production code.
- Do not use `print()` for debugging.
- Do not add temporary debug statements such as `print()`, `pprint()`, or equivalent output.
- Use the standard `logging` module when diagnostic logging is required.
- Keep logging intentional and relevant.
- Do not log sensitive information, credentials, or entire request payloads.
- Tests should verify behavior rather than depend on debug output.