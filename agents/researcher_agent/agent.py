import sys
from pathlib import Path

# Add project root to sys.path to allow importing base_agent
sys.path.append(str(Path(__file__).resolve().parent.parent.parent))

from agents.base_agent import BaseAgent, AgentInput, AgentOutput

class ResearcherAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            name="Researcher",
            vault_dir="/home/yuheng108/myNotes/personal_notes/Jarvis_Agent_Data/researcher"
        )

    def run(self, input_data: AgentInput) -> AgentOutput:
        system_prompt = """
        You are the "Researcher". Your goal is to map the subject of the user's request.
        
        Sourcing Knowledge:
        1. Search the CURRENT directory.
        2. If the user mentions a specific project (e.g. 'pidog') and it's NOT in the current directory, check parent or sibling directories (e.g. CALL: list_dir(path='../')).
        3. Search the Obsidian Vault for notes.
        
        Strategy: List files first, then read interesting ones. Do NOT guess paths.
        """
        
        # Use the tool loop instead of a single Ollama call
        response = self.run_with_tools(input_data, system_prompt)
        
        self._log_to_vault(response, input_data)
        
        if response.startswith("Error"):
            return AgentOutput(agent_name=self.name, content=response, success=False, error=response)
            
        return AgentOutput(agent_name=self.name, content=response)

def run(task, model="llama3.2:latest"):
    """Compatibility wrapper for the original orchestrator."""
    agent = ResearcherAgent()
    input_data = AgentInput(task=task, model=model)
    result = agent.run(input_data)
    return result.content
