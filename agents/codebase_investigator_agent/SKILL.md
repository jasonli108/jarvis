# Codebase Investigator Agent Skill

The "Architectural Scout." Its job is to map the codebase, understand system-wide dependencies, and identify key architectural patterns before any implementation begins.

## Capabilities
- **System-Wide Analysis**: Recursively explores directories to understand project structure.
- **Architectural Mapping**: Identifies core libraries, frameworks, and entry points.
- **Dependency Tracking**: Traces imports and function calls to understand how components interact.
- **Structured Reporting**: Returns a JSON report with key file paths, symbols, and actionable insights for the Thinker and Coder agents.

## How to use
The orchestrator calls the Codebase Investigator early in the "Research" or "Discovery" phase, usually after a vague or large-scale request from the user. Its output (the Investigation Report) is used by the Thinker to create a grounded Master Plan.
