import sys
from pathlib import Path

# Add project root to sys.path to allow importing base_agent
sys.path.append(str(Path(__file__).resolve().parent.parent.parent))

from agents.base_agent import BaseAgent, AgentInput, AgentOutput

class ValidatorAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            name="Validator",
            vault_dir="/home/yuheng108/myNotes/personal_notes/Jarvis_Agent_Data/validator"
        )

    def run(self, input_data: AgentInput) -> AgentOutput:
        print(f"[{self.name}] Validating current work against original intent...")
        
        prompt = f"""
        You are the "Validator" for Jarvis. 
        Your goal is to check for errors, security vulnerabilities, and adherence to requirements.
        
        Session Data: {input_data.task}
        
        Output a brief report on whether the work is correct and if any changes are needed.
        """
        
        response = self._call_llm(prompt, input_data.model)
        self._log_to_vault(response, input_data)
        
        if response.startswith("Error"):
            return AgentOutput(agent_name=self.name, content=self._clean_content(response), success=False, error=response)
            
        return AgentOutput(agent_name=self.name, content=self._clean_content(response))

def run(task, model="llama3.2:latest"):
    """Compatibility wrapper for the original orchestrator."""
    agent = ValidatorAgent()
    input_data = AgentInput(task=task, model=model)
    result = agent.run(input_data)
    return result.content
