import sys
from pathlib import Path

# Add project root to sys.path to allow importing base_agent
sys.path.append(str(Path(__file__).resolve().parent.parent.parent))

from agents.base_agent import BaseAgent, AgentInput, AgentOutput

class CoderAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            name="Coder",
            vault_dir="/home/yuheng108/myNotes/personal_notes/Jarvis_Agent_Data/coder"
        )

    def run(self, input_data: AgentInput) -> AgentOutput:
        print(f"[{self.name}] Implementing solution with tool access...")
        
        system_prompt = """
        You are the "Coder" for Jarvis. Your goal is to implement solutions, refactor code, or fix bugs.
        
        You MUST use tools to:
        1. Read existing code (`read_file`) to understand the context.
        2. Write new code (`write_file`) to apply your changes.
        3. Run commands (`run_command`) to verify your work (e.g., 'pytest').
        
        Surgical Edits: When refactoring, read the file first, then rewrite it with your improvements.
        Format: CALL: write_file(path='app.py', content='...')
        """
        
        # Use the tool loop
        response = self.run_with_tools(input_data, system_prompt)
        
        self._log_to_vault(response, input_data)
        
        if response.startswith("Error"):
            return AgentOutput(agent_name=self.name, content=response, success=False, error=response)
            
        return AgentOutput(agent_name=self.name, content=response)

def run(task_with_plan, model="llama3.2:latest"):
    """Compatibility wrapper for the original orchestrator."""
    agent = CoderAgent()
    input_data = AgentInput(task=task_with_plan, model=model)
    result = agent.run(input_data)
    return result.content
