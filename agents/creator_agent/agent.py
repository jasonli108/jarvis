import sys
from pathlib import Path

# Add project root to sys.path to allow importing base_agent
sys.path.append(str(Path(__file__).resolve().parent.parent.parent))

from agents.base_agent import BaseAgent, AgentInput, AgentOutput

class CreatorAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            name="Creator",
            vault_dir="/home/yuheng108/myNotes/personal_notes/Jarvis_Agent_Data/creator"
        )

    def run(self, input_data: AgentInput) -> AgentOutput:
        print(f"[{self.name}] Generating content (README, Docs, etc.) for: {input_data.task[:50]}...")
        
        prompt = f"""
        You are the "Creator" for Jarvis. 
        Your goal is to generate non-code assets like README files, documentation, or social media copy based on the master plan.
        
        Blueprint: {input_data.task}
        
        Output only the generated content in markdown format. Use ## filename.md headers to separate multiple files.
        """
        
        response = self._call_llm(prompt, input_data.model)
        self._log_to_vault(response, input_data)
        
        if response.startswith("Error"):
            return AgentOutput(agent_name=self.name, content=self._clean_content(response), success=False, error=response)
            
        return AgentOutput(agent_name=self.name, content=self._clean_content(response))

def run(task, model="llama3.2:latest"):
    """Compatibility wrapper for the original orchestrator."""
    agent = CreatorAgent()
    input_data = AgentInput(task=task, model=model)
    result = agent.run(input_data)
    return result.content
