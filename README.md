# Jarvis Multi-Agent Orchestrator

Jarvis is a Python-based multi-agent orchestrator inspired by **OpenClaw**. It coordinates specialized sub-agents to solve complex technical tasks autonomously.

See [VISION.md](VISION.md) for architectural trade-offs and project goals.

## 🚀 Key Features

- **Multi-Agent Collaboration**: Orchestrator routes tasks between specialized agents (Thinker, Coder, Researcher, etc.).
- **Dynamic Skills Framework**: Inject domain-specific expert knowledge (e.g., GitHub, Obsidian) into agents on the fly, inspired by OpenClaw.
- **Multi-Model Support**: Native support for NVIDIA AI Foundation, MoonshotAI, and local Ollama models.
- **Dynamic Tooling**: Agents can use `read_file`, `write_file`, `patch_file`, `run_command`, and more.
- **Safety First**: Trusted directory enforcement, preflight checks for shell commands, and multi-agent safety guidelines.
- **Obsidian Integration**: Automatic logging and reasoning capture in an Obsidian vault.
- **System Diagnostics**: Built-in `doctor` command for health checks.

## 🛠 Usage

Ensure you have your virtual environment active and `.env` configured.

```bash
# Start an interactive chat session
python orchestrator.py chat

# Run a system health check (Inspired by OpenClaw)
python orchestrator.py doctor

# List available agents and their built-in roles
python orchestrator.py list

# List dynamic skills available for context injection
python orchestrator.py skills
```

## 📂 Project Structure

- `orchestrator.py`: Main entry point and **Brain** router.
- `agents/`: Directory containing the specialized sub-agents:
  - **The Strike Team (7 Workers)**: Thinker, Coder, Researcher, Librarian, Creator, Extractor, Doctor.
  - **Internal Systems**: Memory, Validator, Codebase Investigator.
- `skills/`: Domain-specific expert knowledge injected into agents on demand (e.g., `github/SKILL.md`).
- `config.py`: Central configuration for models and trusted paths.
- `agents/tools.py`: Shared toolset for file manipulation and command execution.

## ⚖ Safety & Ethics

Jarvis follows strict safety protocols:
- **No Git Stash/Branch Switching** without explicit user request.
- **Preflight Checks** on shell commands to prevent script injection or shell bleed.
- **Human-in-the-Loop** confirmation for non-trusted directory access.
