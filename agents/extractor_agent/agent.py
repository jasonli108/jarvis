import sys
from pathlib import Path

# Add project root to sys.path to allow importing base_agent
sys.path.append(str(Path(__file__).resolve().parent.parent.parent))

from agents.base_agent import BaseAgent, AgentInput, AgentOutput

class ExtractorAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            name="Extractor",
            vault_dir="/home/yuheng108/myNotes/personal_notes/Jarvis_Agent_Data/extractor"
        )

    def run(self, input_data: AgentInput) -> AgentOutput:
        print(f"[{self.name}] Extracting structured data from: {input_data.task[:50]}...")
        
        prompt = f"""
        You are the "Extractor" for Jarvis. 
        Your goal is to parse unstructured text and extract specific data points or "technical bricks".
        
        Input: {input_data.task}
        
        Output only the extracted data points in a structured format (like JSON or bullet points).
        """
        
        response = self._call_llm(prompt, input_data.model)
        self._log_to_vault(response, input_data)
        
        if response.startswith("Error"):
            return AgentOutput(agent_name=self.name, content=self._clean_content(response), success=False, error=response)
            
        return AgentOutput(agent_name=self.name, content=self._clean_content(response))

def run(task, model="llama3.2:latest"):
    """Compatibility wrapper for the original orchestrator."""
    agent = ExtractorAgent()
    input_data = AgentInput(task=task, model=model)
    result = agent.run(input_data)
    return result.content
