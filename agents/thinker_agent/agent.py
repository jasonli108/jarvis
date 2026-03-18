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
        history = input_data.context.get("history", "No history yet.")
        return f"""
        You are the Technical Lead. Your goal is to SOLVE the user's request.
        
        User Request: {input_data.task}
        ACTUAL FILES IN CURRENT DIRECTORY: {current_files}
        
        EXECUTION HISTORY (IMPORTANT):
        {history}
        
        Instructions:
        1. FIRST, check the history. If this request (or a similar one) was previously refused for ethical or technical reasons, ADOPT that refusal in your strategy.
        2. SECOND, if the architecture is already mapped in the history (via 'codebase_investigator_agent' or 'researcher_agent'), DO NOT repeat research. Move directly to a technical strategy for fixing or building the solution.
        3. THIRD, if the architecture is NOT mapped, start with 'codebase_investigator_agent' to understand the project structure.
        4. FOURTH, prioritize ACTION. If you have identified bugs, your strategy should be to FIX them using the 'coder_agent'.
        
        Your output should be a clear, dry, technical roadmap for solving the problem.
        """

    def _get_routing_prompt(self, input_data: AgentInput) -> str:
        history = input_data.context.get("history", "No history yet.")
        agents = input_data.context.get("available_agents", "thinker_agent, coder_agent, researcher_agent, librarian_agent, extractor_agent, creator_agent, validator_agent, codebase_investigator_agent")
        skills = input_data.context.get("available_skills", "None")
        
        return f"""
        You are the Routing Logic. Decide the NEXT step based on the execution history.
        
        User Goal: {input_data.task}
        Available Agents: {agents}
        Available Skills: {skills}
        
        Execution History:
        {history}
        
        CRITICAL RULES:
        1. If the goal is not met, pick the most appropriate agent.
        2. PRIORITIZE ACTION: If bugs or tasks are identified and files are mapped, call 'coder_agent' to implement the fix.
        3. AVOID LOOPING: If an agent's recent result is already in the history, do NOT call the same agent with the same task.
        4. If you need a deep architectural analysis, call 'codebase_investigator_agent'.
        5. If the task is finished (all goals achieved), return "finish".
        6. You can assign relevant 'Available Skills' to the agent by adding them to the 'skills' list in your JSON output.
        
        MULTI-AGENT SAFETY (Inspired by OpenClaw):
        - Do NOT create/apply/drop 'git stash' entries unless explicitly requested.
        - Do NOT switch branches or check out different branches unless explicitly requested.
        - Avoid broad, destructive commands (e.g. 'rm -rf *') without absolute certainty.
        - If a task involves many files, instruct the 'coder_agent' to handle them incrementally or use the 'patch_file' tool.
        - Always verify changes using 'validator_agent' or by running tests.
        
        REQUIRED FORMAT:
        ```json
        {{
            "next_agent": "agent_name",
            "task_for_agent": "specific technical instructions",
            "skills": ["skill_1", "skill_2"],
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
