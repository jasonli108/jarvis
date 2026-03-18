---
name: python-expert
description: Write idiomatic, modern, and efficient Python code. Use when developing or refactoring Python applications.
---

# Python Expert Skill

This skill provides expert guidance for writing high-quality Python code.

## Idiomatic Python (Pythonic)

- **Prefer List Comprehensions**: `[x**2 for x in range(10)]` instead of `map()` or loops.
- **Use `with` for Resources**: Ensures files and connections are closed correctly.
- **Enumerate Over `range(len())`**: Use `for i, item in enumerate(items):`.
- **Zip for Parallel Iteration**: Use `for a, b in zip(list_a, list_b):`.

## Modern Features (Python 3.10+)

- **Type Hinting**: Always use type hints for clarity and tool support (`def greet(name: str) -> str:`).
- **Structural Pattern Matching**: Use `match` and `case` for complex branching.
- **f-strings**: Prefer `f"Hello {name}"` over `.format()` or `%`.
- **Pathlib**: Prefer `from pathlib import Path` over `os.path`.

## Robustness & Error Handling

- **Catch Specific Exceptions**: Avoid `except Exception:`. Catch the exact error expected (e.g., `FileNotFoundError`).
- **Use Logging**: Prefer the `logging` module over `print()` for debugging.
- **Pydantic**: Use for data validation and configuration management.

## Performance

- **Avoid Global Variables**: Accessing locals is faster.
- **Use `set` for Membership Checks**: Much faster than lists for `item in collection`.
- **Generator Expressions**: Use `sum(x**2 for x in data)` to save memory.

## Styling & Formatting

- **PEP 8**: Follow standard Python style guidelines.
- **Black/Isort**: Use these tools for consistent formatting and import sorting.
- **Docstrings**: Include descriptive docstrings for all modules, classes, and functions.
