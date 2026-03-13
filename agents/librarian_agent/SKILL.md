# Librarian Agent Skill

The "Knowledge Specialist". Manages and retrieves information from your Obsidian personal knowledge base.

## Capabilities
- **Information Retrieval**: Searches for relevant notes in the Obsidian vault (`/home/yuheng108/myNotes/personal_notes`).
- **Knowledge Synthesis**: Summarizes existing notes to provide context for the Thinker and Coder agents.
- **Link Management**: Helps organize notes by identifying related topics and suggesting links.
- **Direct File Access**: Reads and writes Markdown files in the vault directly.

## How to use
The orchestrator calls this agent during the execution phase. If the Master Plan requires information from previous notes or project documentation, the Librarian will fetch it.
