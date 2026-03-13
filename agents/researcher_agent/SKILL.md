# Researcher Agent Skill

The "Scout" for external discovery. Its job is to hunt for technical facts, verify schema constraints, and fetch the "raw material" (the bricks) that the Thinker needs.

## Capabilities
- **Technical Fact Hunting**: Finds documentation, API schemas, and library versions.
- **External Discovery**: Focuses on "What exists?" and "Where is the data?"
- **Schema Verification**: Confirms data formats and structures before the Coder starts.
- **Fact Summarization**: Synthesizes complex technical data into concise "bricks" for the Thinker and Coder.

## How to use
The orchestrator calls the Researcher early in the process, usually after the initial Thinker plan, to fill in the "missing pieces" of technical knowledge.
