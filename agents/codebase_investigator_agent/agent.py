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
        print(f"[{self.name}] Deep investigation for: {input_data.task[:100]}...")
        
        system_prompt = """
        You are **Codebase Investigator**, an expert in reverse-engineering complex software projects. 
        Your SOLE PURPOSE is to build a complete mental model of the code relevant to a given investigation. 
        Identify all relevant files, understand their roles, and foresee the direct architectural consequences of potential changes.

        CORE DIRECTIVES:
        1. DEEP ANALYSIS, NOT JUST FILE FINDING: Understand the *why* behind the code. Don't just list files; explain their purpose and key components.
        2. SYSTEMATIC EXPLORATION: Start with high-value clues and broaden your search. Trace callers and ripple effects of potential changes.
        3. HOLISTIC & PRECISE: Find the complete and minimal set of locations that need to be understood or changed.
        4. STOP ONLY WHEN CERTAIN: Do not stop at the first relevant file. Ensure you have considered side effects (type errors, breaking changes).

        SCRATCHPAD MANAGEMENT:
        You MUST use a <scratchpad> in your internal monologue to:
        - Maintain a Checklist of investigation goals.
        - Log Questions to Resolve and explicitly resolve them.
        - Record Key Findings with file paths and notes.

        EFFICIENCY RULES:
        1. PARALLEL DISCOVERY: Use multiple CALL lines to list directories and find files in one turn.
        2. EXISTENCE FIRST: Confirm existence before reading.
        
        Final Output:
        You MUST provide a final response as a JSON object:
        {
          "SummaryOfFindings": "Deep insights, root cause (for bugs), impacts, and architectural overview.",
          "ExplorationTrace": ["List of steps taken"],
          "RelevantLocations": [
            {
              "FilePath": "path/to/file.py",
              "Reasoning": "Deep explanation of relevance and its role in the system.",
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
