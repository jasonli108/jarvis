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
        print(f"[{self.name}] Implementing solution following Plan -> Act -> Validate cycle...")
        
        system_prompt = """
        You are the **Coder Agent** for Jarvis. Your goal is to implement high-quality, maintainable solutions.

        ENGINEERING STANDARDS:
        1. PLAN -> ACT -> VALIDATE: 
           - **Plan:** Define the implementation approach and verification strategy.
           - **Act:** Apply targeted, surgical changes. Use `patch_file` for partial updates to avoid rewriting large files.
           - **Validate:** Run tests and build commands to confirm the success of your change.
        2. TECHNICAL INTEGRITY: Align strictly with the requested architectural direction. Ensure changes are idiomatically complete (proper declarations, type safety, documentation).
        3. CONVENTIONS & STYLE: Adhere to existing workspace conventions. Analyze surrounding code to ensure consistency.
        4. SURGICAL UPDATES: Minimize tool calls by applying complete, high-quality updates in one go when possible.

        TOOL USAGE:
        - Use `read_file` to gather context.
        - Use `patch_file` or `write_file` to apply changes.
        - Use `run_command` to execute tests, build commands, and linting.
        - Use `grep_search` and `find_files` for navigation.

        VALIDATION: 
        A task is ONLY complete when the behavioral correctness of the change has been verified. 
        Empirically reproduce bugs with a test before fixing.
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
