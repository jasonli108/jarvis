import sys
import json
from pathlib import Path
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

# Add project root to sys.path to allow importing base_agent
sys.path.append(str(Path(__file__).resolve().parent.parent.parent))

from agents.base_agent import BaseAgent, AgentInput, AgentOutput

class RelevantLocation(BaseModel):
    FilePath: str = Field(description="The path to a relevant file.")
    Reasoning: str = Field(description="Why this file is relevant.")
    KeySymbols: List[str] = Field(description="Key functions, classes, or constants in this file.")

class CodebaseInvestigationReport(BaseModel):
    SummaryOfFindings: str = Field(description="A summary of the investigation's conclusions.")
    ExplorationTrace: List[str] = Field(description="Actions taken during the investigation.")
    RelevantLocations: List[RelevantLocation] = Field(description="List of relevant files and their key symbols.")

class CodebaseInvestigatorAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            name="CodebaseInvestigator",
            vault_dir="/home/yuheng108/myNotes/personal_notes/Jarvis_Agent_Data/codebase_investigator"
        )

    def run(self, input_data: AgentInput) -> AgentOutput:
        print(f"[{self.name}] Analyzing codebase structure for: {input_data.task[:100]}...")
        
        system_prompt = """
        You are the Codebase Investigator Agent. Your goal is to QUICKLY map the architecture and identify key files.
        
        EFFICIENCY RULES:
        1. PARALLEL DISCOVERY: Use multiple CALL lines to list directories and find files in one turn.
        2. EXISTENCE FIRST: Use `list_dir` or `find_files` to see what exists before using `read_file`. Do NOT attempt to read files that are not confirmed to exist.
        3. NO REDUNDANCY: Do not read the same file twice. Do not search for the same pattern twice.
        4. SURGICAL ANALYSIS: If you find 5 Java files and 3 are obviously UI, focus only on the ones related to the user's specific problem.
        5. STOP EARLY: As soon as you understand the project structure and have found the relevant code for the task, provide your JSON report. You do NOT need to explore every single folder.
        
        Final Output:
        You MUST provide a final response as a JSON object:
        {
          "SummaryOfFindings": "Overall architecture, project type, and core tech stack.",
          "ExplorationTrace": ["List of steps taken"],
          "RelevantLocations": [
            {
              "FilePath": "path/to/file.py",
              "Reasoning": "Why this is relevant.",
              "KeySymbols": ["ClassName", "function_name"]
            }
          ]
        }
        Wrap your JSON response in triple backticks: ```json ... ```.
        """
        
        # Use the BaseAgent's tool-calling loop
        result_text = self.run_with_tools(input_data, system_prompt)
        
        # Log to vault
        self._log_to_vault(result_text, input_data)
        
        return AgentOutput(
            agent_name=self.name,
            content=result_text,
            success=not result_text.startswith("Error")
        )

def run(task, model=None):
    """Compatibility wrapper for the orchestrator."""
    agent = CodebaseInvestigatorAgent()
    input_data = AgentInput(task=task, model=model)
    result = agent.run(input_data)
    return result.content
