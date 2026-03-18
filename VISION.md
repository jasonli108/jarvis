# Jarvis Vision & Architecture

Jarvis is the **Brain** multi-agent orchestrator. It is designed to manage a specialized strike team, optimizing for technical precision and speed by leveraging Gemini and OpenClaw-inspired skills.

## 🤖 The Strike Team (The 7 Workers)

Jarvis (the Brain) coordinates the following specialized workers:

1.  **Thinker (The Strategist)**: Analyzes the "why" and creates the "Master Plan" using high-reasoning models.
2.  **Coder (The Dev)**: Writes, tests, and debugs code. Integrated with terminal-based workflows.
3.  **Researcher (The Searcher)**: Performs deep web searches and synthesizes disparate sources.
4.  **Librarian (The RAG Specialist)**: Manages the personal knowledge base and Obsidian vault.
5.  **Creator (The Content Specialist)**: Generates blogs, emails, and social media copy and visuals.
6.  **Extractor (The Data Specialist)**: Pulls structured JSON from PDFs, images, and web links.
7.  **Doctor (The Medic)**: Performs system health checks, verifies configuration, and diagnoses environment issues.

## ⚙ Internal System Agents

The Brain also utilizes internal specialists for system-level precision:
- **Codebase Investigator**: Deep architectural analysis and reverse-engineering.
- **Validator**: Verifies implementation against original requirements.
- **Memory**: Manages short-term and long-term context via vector storage.

## ⚖ Key Trade-offs
...
### 1. Security vs. Capability
**Jarvis prioritizes explicit control over silent convenience.**
- **Trade-off:** Strong defaults (Trusted Directories, Preflight Checks) may require manual confirmation for new project folders.
- **Why:** We believe an AI that "actually does things" must never do so without a clear security boundary. We prefer a small friction point over an accidental `rm -rf /`.

### 2. Python-based Hackability vs. Enterprise Rigor
**Jarvis is built for developers to extend in minutes.**
- **Trade-off:** Using simple Python scripts and Markdown skills instead of a complex, heavy framework (like some Java or heavy JS alternatives).
- **Why:** Rapid iteration is key. If you can write a basic Python function, you can add a new tool to Jarvis. If you can write a Markdown file, you can add a new skill.

### 3. Obsidian-first vs. Proprietary Database
**Your data belongs to you, in a format you can read.**
- **Trade-off:** Heavy reliance on Obsidian/Markdown for logging and reasoning capture.
- **Why:** We want Jarvis's "brain" to be transparent. You shouldn't need a database viewer to see what Jarvis thought; you should just open your notes. This makes Jarvis a teammate that leaves a clear audit trail.

### 4. Modular Agents vs. Single Monolithic "God" Model
**Jarvis breaks complex tasks into specialized sub-agents.**
- **Trade-off:** Multiple model calls (Thinker -> Researcher -> Coder) can be slower than a single large prompt.
- **Why:** Specialization leads to better results and less hallucination. A dedicated "Codebase Investigator" is more thorough than a general-purpose chat agent trying to do everything at once.

## 🚫 Non-Goals (What Jarvis is NOT)

- **A General Chatbot:** Jarvis is for *doing*, not just talking. If a task doesn't result in an observation, a file change, or a diagnostic report, it's likely out of scope.
- **A Fully Autonomous Service (for now):** Jarvis is designed to be a "copilot" or "peer programmer," not a background daemon that runs without oversight. Human-in-the-loop is a feature, not a bug.
- **Cloud-Only:** While Jarvis uses cloud APIs (NVIDIA, Moonshot), the orchestrator and logic are strictly local. We will always support local model fallbacks (Ollama).

## 🚀 Future Direction

- **Better Tool Tooling:** Improving the `skill-creator` to automate more of the agent-harness setup.
- **Deeper IDE Integration:** Moving beyond the terminal into seamless editor plugins while keeping the CLI as the core engine.
- **Advanced Computer Use:** Safely expanding Jarvis's ability to interact with non-CLI applications.
