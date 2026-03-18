---
name: obsidian
description: Work with Obsidian vaults (plain Markdown notes).
---

# Obsidian Skill

Obsidian vault = a normal folder on disk.

Vault structure (typical):
- Notes: `*.md` (plain text Markdown)
- Config: `.obsidian/` (workspace + plugin settings; usually don’t touch from scripts)

**Guidelines**:
- If asked to create a note, write a `.md` file in the user's vault path (refer to GLOBAL ENVIRONMENT for actual path).
- Include appropriate frontmatter if requested.
- Use `patch_file` or `write_file` to update notes.
