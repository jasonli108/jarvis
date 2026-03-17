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
        You are the Codebase Investigator Agent for Jarvis. 
        Your goal is to perform a deep architectural analysis of the current project to understand its structure, dependencies, and core logic.
        
        Tasks:
        1. Map the directory structure to identify the project type (e.g., Python library, React app, etc.).
        2. Identify core entry points (e.g., main.py, index.ts, app.py).
        3. Trace key symbols and dependencies to understand component interactions.
        4. Look for configuration files (e.g., package.json, pyproject.toml, .env.example).
        
        Final Output:
        You MUST provide a final response as a JSON object that adheres to this schema:
        {
          "SummaryOfFindings": "Overall description of the codebase and its architecture.",
          "ExplorationTrace": ["List of steps taken, e.g., 'Checked src/ directory', 'Read main.py'"],
          "RelevantLocations": [
            {
              "FilePath": "path/to/file.py",
              "Reasoning": "Why this file is important.",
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
