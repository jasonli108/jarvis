---
name: summarize
description: Content summarization for large files or tool outputs. Use when you need a concise, high-signal overview of complex data.
---

# Summarization Expert

This skill provide techniques for distilling large amounts of information into actionable summaries.

## Strategies

### 1. High-Signal Extraction
Focus on the **core findings**, **conclusions**, and **actionable items**. Strip away boilerplate, fluff, and filler words.

### 2. Structured Output
Use Markdown to structure the summary for easy reading:
- **TL;DR**: A 1-2 sentence overview.
- **Key Points**: A bulleted list of the most important facts.
- **Next Steps**: Any actions required based on the information.

### 3. Progressive Detail
If summarizing for another agent, provide just enough context for them to take the next step. Don't drown them in details unless requested.

### 4. Technical Precision
Retain specific version numbers, paths, and technical terms. Do not over-generalize.

## Use Cases
- Summarizing a long `git log`.
- Providing an overview of a large codebase after a `grep_search`.
- Condensing a multi-step execution trace into a single outcome report.
