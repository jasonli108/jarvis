---
name: tmux
description: Remote-control tmux sessions for interactive CLIs by sending keystrokes and scraping pane output.
---

# tmux Session Control

Control tmux sessions by sending keystrokes and reading output. Essential for managing long-running interactive sessions.

## When to Use
- Sending input to interactive terminal applications.
- Scraping output from long-running processes in tmux.
- Navigating tmux panes/windows programmatically.
- Checking on background work in existing sessions.

## Common Commands

### List Sessions
```bash
tmux list-sessions
tmux ls
```

### Capture Output
```bash
# Last 20 lines of pane
tmux capture-pane -t shared -p | tail -20

# Entire scrollback
tmux capture-pane -t shared -p -S -
```

### Send Keys
```bash
# Send text + Enter
tmux send-keys -t shared "y" Enter

# Send special keys
tmux send-keys -t shared C-c          # Ctrl+C
tmux send-keys -t shared C-d          # Ctrl+D (EOF)
```

## Patterns
- Always check if a session exists before sending keys.
- Use `capture-pane` frequently to monitor progress.
