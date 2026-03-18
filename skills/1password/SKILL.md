---
name: 1password
description: Manage secrets and credentials securely using the 1Password CLI (op).
---

# 1Password (op) CLI Expertise

Securely manage API keys, passwords, and other secrets.

## When to Use
- You need a secure API key or credential for a tool or service.
- You need to store a newly generated secret.
- You need to list available credentials.

## Core Commands

### Authentication
```bash
# Sign in (if not already authenticated)
eval "$(op signin)"
```

### Retrieval
```bash
# Read a secret by its path/field
op read "op://Private/MyAPIKey/credential"

# Read a TOTP (One-Time Password)
op item get "MyService" --otp
```

### Searching
```bash
# List all items
op item list

# Search for a specific item
op item get "OpenAI"
```

### Creation
```bash
# Create a new secret
op item create --category=login --title="My New App" "username=user" "password=pass"
```

## Safety & Best Practices
- **NEVER** log or print a secret in plain text to the console or the Obsidian vault.
- Always use the `op read` command directly in your execution if possible, rather than storing the secret in a variable.
- If you must use a secret, ensure it is passed through environment variables, not command line arguments.
