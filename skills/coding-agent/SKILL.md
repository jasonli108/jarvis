---
name: coding-agent
description: Delegate coding tasks to background sub-agents (e.g., using Aider, Claude Code, or Codex CLI).
---

# Coding Agent Expertise

Use this skill when you need to delegate complex, iterative coding tasks to a specialized coding agent CLI (like `aider`, `claude`, or `codex`). 

## Key Concepts
Coding agents are interactive terminal applications. When spawning them via `run_command`, you must ensure they run non-interactively or provide them with a pseudo-terminal (PTY) wrapper if necessary.

## Best Practices
1. **Targeted Directories**: Always run the agent in the specific directory it needs to modify to prevent it from wandering.
   ```bash
   cd ~/my-project && aider "Fix the login bug in auth.py" --no-auto-commits
   ```
2. **One-Shot Tasks**: For quick prompts, use flags that auto-approve and exit immediately.
   ```bash
   # Example with a generic coding CLI
   coding-cli --auto-approve --message "Build a dark mode toggle"
   ```
3. **Reviewing PRs**: Never run an agent to review code in the main branch. Clone the repo to a temporary directory or use a `git worktree`.
   ```bash
   REVIEW_DIR=$(mktemp -d)
   git clone https://github.com/user/repo.git $REVIEW_DIR
   cd $REVIEW_DIR && gh pr checkout 130
   # run agent here
   ```

## Rules
- **Do not** manually patch files if you have explicitly delegated the task to a coding agent. Wait for the agent to finish.
- If the agent fails, diagnose the error output and adjust the prompt or directory scope.
