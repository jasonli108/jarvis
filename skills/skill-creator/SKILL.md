---
name: skill-creator
description: Create or update Jarvis skills. Use when designing, structuring, or packaging skills with instructions and references.
---

# Skill Creator

This skill provides expert guidance for creating effective Jarvis skills.

## About Jarvis Skills

Skills are modular packages that extend Jarvis's capabilities by providing specialized knowledge and workflows. They act as "onboarding guides" for specific domains, transforming Jarvis from a general-purpose agent into a specialized expert.

### Anatomy of a Skill

Every Jarvis skill consists of a directory containing a `SKILL.md` file:

```
skills/skill-name/
└── SKILL.md (required)
    ├── YAML frontmatter metadata (required)
    │   ├── name: (required)
    │   └── description: (required)
    └── Markdown instructions (required)
```

## Step-by-Step Skill Creation

### 1. Naming
- Use lowercase letters, digits, and hyphens (e.g., `python-expert`, `git-helper`).
- Keep it short and descriptive.

### 2. Frontmatter
- `name`: The machine-readable name.
- `description`: Crucial for triggering. Include **what** it does and **when** to use it.

### 3. Body
- Provide clear, concise, and technical instructions.
- Use imperative language ("Do this", "Check that").
- Include command examples and best practices.

### 4. Implementation
- Create the directory: `mkdir -p skills/new-skill`
- Write the file: `write_file(path='skills/new-skill/SKILL.md', content='...')`
- Register it: Update the skills list in the `README.md` if necessary (though the orchestrator discovers them automatically).

## Principles
- **Conciseness**: Don't waste tokens. Only include non-obvious expertise.
- **Action-Oriented**: Focus on how to *do* things with the specific tool or domain.
- **Surgical**: Encourage the use of `patch_file` for updates to avoid rewriting large files.
