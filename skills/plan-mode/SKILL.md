---
name: plan-mode
description: A structured planning workflow for designing implementation strategies before execution.
---

# Plan Mode

Use this skill when you need a high-quality, structured plan for a complex task.

## Workflow Phases

### Phase 1: Requirements Understanding
- Analyze the user's request to identify core requirements and constraints.
- Identify every piece of information needed for future actions.

### Phase 2: Project Exploration
- Use read-only tools (`read_file`, `grep_search`, `find_files`, `list_dir`) to explore the project.
- Identify existing patterns, conventions, and architectural decisions.

### Phase 3: Design & Planning
- Create a detailed implementation plan with clear steps.
- The plan MUST include:
  - Iterative development steps (e.g., "Implement X, then verify with test Y").
  - Specific verification steps (unit tests, manual checks, build commands).
  - File paths, function signatures, and code snippets where helpful.
- Foresee the ripple effects of changes.

### Phase 4: Review & Approval
- Present the plan to the user or the main orchestrator for approval.
- Only proceed to implementation once the plan is solid.

## Constraints
- While planning, do NOT modify source code or configuration files.
- Focus on understanding and strategy.
