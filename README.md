# Jarvis Multi-Agent Orchestrator

Jarvis is a Python-based multi-agent orchestrator designed to discover and coordinate between specialized sub-agents. Each agent is defined in its own directory with a `SKILL.md` file describing its capabilities.

## Structure

- `orchestrator.py`: Main entry point for the Jarvis orchestrator.
- `agents/`: Directory containing sub-agents.
  - `<agent_name>/`: Specific agent directory.
    - `SKILL.md`: Description of the agent's skills and capabilities.
    - `agent.py`: Implementation of the agent's logic.

## Usage

To start the orchestrator:

```bash
python orchestrator.py
```

You can then enter your tasks one after another. Type `exit` or `quit` to stop the session.
