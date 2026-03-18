---
name: github
description: Interact with GitHub issues, PRs, and repos using the gh CLI.
---

# GitHub Skill

This skill provides expertise in interacting with GitHub using the `gh` CLI tool.

**Guidelines**:
- Before creating a PR, check existing PRs with `gh pr list`.
- Use `gh issue list` to see current tasks.
- If asked to comment on an issue, use `gh issue comment <number> -b "your comment"`.
- When viewing a PR, use `gh pr view <number> --comments` to read the context.
- Never wrap issue numbers in backticks when you want auto-linking on GitHub (e.g., use `#123` not `#123`).
