import sys
from pathlib import Path

# Add project root to sys.path to allow importing base_agent
sys.path.append(str(Path(__file__).resolve().parent.parent.parent))

from agents.base_agent import BaseAgent, AgentInput, AgentOutput

class ThinkerAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            name="Thinker",
            vault_dir="/home/yuheng108/myNotes/personal_notes/Jarvis_Agent_Data/thinker"
        )

    def run(self, input_data: AgentInput) -> AgentOutput:
        # Check if we are in 'routing' mode via context
        mode = input_data.context.get("mode", "plan")
        
        if mode == "route":
            prompt = self._get_routing_prompt(input_data)
        else:
            prompt = self._get_planning_prompt(input_data)
            
        response = self._call_llm(prompt, input_data.model)
        self._log_to_vault(response, input_data)
        
        if response.startswith("Error"):
            return AgentOutput(agent_name=self.name, content=self._clean_content(response), success=False, error=response)
            
        return AgentOutput(agent_name=self.name, content=self._clean_content(response))

    def _get_planning_prompt(self, input_data: AgentInput) -> str:
        current_files = input_data.context.get("current_files", "Unknown")
        return f"""
        You are the Technical Lead. Solve the user's request by analyzing the current codebase.
        
        User Request: {input_data.task}
        ACTUAL FILES IN CURRENT DIRECTORY: {current_files}
        
        Instructions:
        1. FIRST, use 'researcher_agent' to map the codebase and understand the subject (e.g. if the user says 'inspect pidog', find where 'pidog' is).
        2. SECOND, develop a strategy based on what is ACTUALLY found.
        3. THIRD, verify all assumptions by reading files before proposing changes.
        
        Keep the strategy technical, dry, and grounded in the listed files.
        """

    def _get_routing_prompt(self, input_data: AgentInput) -> str:
        history = input_data.context.get("history", "No history yet.")
        agents = input_data.context.get("available_agents", "thinker_agent, coder_agent, researcher_agent, librarian_agent, extractor_agent, creator_agent, validator_agent")
        
        return f"""
        You are the Routing Logic. Decide the NEXT step based on the execution history.
        
        User Goal: {input_data.task}
        Available Agents: {agents}
        
        Execution History:
        {history}
        
        CRITICAL RULES:
        1. If the goal is not met, pick the most appropriate agent from the list.
        2. If you need to explore a file path or find where a project is, call 'researcher_agent'.
        3. If the task is finished (all steps complete), return "finish".
        4. You MUST respond with ONLY a JSON object wrapped in triple backticks: ```json ... ```
        5. DO NOT provide any preamble or commentary outside the JSON block.
        6. Ensure the JSON is properly escaped, especially newlines in long strings.
        
        REQUIRED FORMAT:
        ```json
        {{
            "next_agent": "agent_name",
            "task_for_agent": "specific technical instructions",
            "reason": "short explanation of why this agent was chosen"
        }}
        ```
        """

def run(task, model="llama3.2:latest"):
    """Compatibility wrapper for the original orchestrator."""
    agent = ThinkerAgent()
    input_data = AgentInput(task=task, model=model)
    result = agent.run(input_data)
    return result.content

if __name__ == "__main__":
    # Test for the thinker agent
    print(run("Build a simple Python web server"))
