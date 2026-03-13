# Validator Agent Skill

The "Quality Controller." This agent verifies the output of other agents (like the Coder) against the Master Plan and the original user requirements.

## Capabilities
- **Verification**: Checks if the generated code or content meets all the requirements.
- **Consistency Check**: Ensures the implementation aligns with the Thinker's Master Plan.
- **Error Identification**: Flags potential issues, missing features, or logical errors.

## How to use
The orchestrator calls this agent after the Execution phase (e.g., after the Coder Agent).
