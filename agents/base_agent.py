from abc import ABC, abstractmethod
from typing import Optional, Any, Dict, List
from pathlib import Path
from datetime import datetime
import json
import re
import requests
from pydantic import BaseModel, Field
from .tools import get_default_tools, Tool

class AgentInput(BaseModel):
    """Standardized input for all agents."""
    task: str
    context: Optional[Dict[str, Any]] = Field(default_factory=dict)
    model: str = "llama3.2:latest"

class AgentOutput(BaseModel):
    """Standardized output for all agents."""
    agent_name: str
    content: str
    success: bool = True
    error: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.now)

class BaseAgent(ABC):
    """
    Standardized Base Class for Jarvis Agents.
    Now with Tool Calling capabilities.
    """
    def __init__(self, name: str, vault_dir: Optional[str] = None):
        self.name = name
        self.vault_dir = Path(vault_dir) if vault_dir else None
        self.ollama_url = "http://localhost:11434/api/generate"
        self.tools = get_default_tools()

    def _call_ollama(self, prompt: str, model: str) -> str:
        """Internal helper for Ollama API calls."""
        payload = {"model": model, "prompt": prompt, "stream": False}
        try:
            response = requests.post(self.ollama_url, json=payload, timeout=60)
            response.raise_for_status()
            return response.json().get("response", "Error: No response from Ollama.")
        except requests.exceptions.ConnectionError:
            return f"Error: Could not connect to Ollama on {self.ollama_url}"
        except Exception as e:
            return f"Error calling Ollama: {str(e)}"

    def _execute_tool_call(self, tool_call_str: str) -> str:
        """Parses and executes a tool call like CALL: read_file(path='main.py')"""
        try:
            # Simple regex parser for CALL: tool_name(arg1=val1, ...)
            match = re.match(r"CALL:\s*(\w+)\((.*)\)", tool_call_str)
            if not match:
                return "Error: Invalid tool call format. Use CALL: tool_name(arg='val')"
            
            tool_name = match.group(1)
            args_str = match.group(2)
            
            # Use a safer evaluation for arguments if possible, or simple parsing
            # For now, a simple split on comma (be careful with nested commas)
            # This is a basic version for Jarvis V1 Tool Use.
            kwargs = {}
            if args_str.strip():
                for pair in args_str.split(","):
                    if "=" in pair:
                        k, v = pair.split("=", 1)
                        kwargs[k.strip()] = v.strip().strip("'").strip('"')
            
            if tool_name in self.tools:
                return self.tools[tool_name].execute(**kwargs)
            else:
                return f"Error: Tool '{tool_name}' not found."
        except Exception as e:
            return f"Error parsing tool call: {str(e)}"

    def run_with_tools(self, input_data: AgentInput, system_prompt: str) -> str:
        """
        Runs an agent with an iterative tool-calling loop.
        """
        import os
        cwd = os.getcwd()
        project_name = os.path.basename(cwd)
        try:
            current_files = ", ".join(os.listdir("."))
        except:
            current_files = "Could not list files."

        env_context = f"""
        GLOBAL ENVIRONMENT:
        - Current Working Directory (CWD): {cwd}
        - Project Name: {project_name}
        - Files in CWD: {current_files}
        - Obsidian Vault: /home/yuheng108/myNotes/personal_notes
        - Current OS: Linux
        """
        
        full_prompt = f"SYSTEM: {system_prompt}\n\n{env_context}\n\nUSER: {input_data.task}\n\nAvailable Tools:\n"
        for t in self.tools.values():
            full_prompt += f"- {t.name}: {t.description}\n"
        
        full_prompt += """
        INSTRUCTIONS:
        1. Use tools to gather information before answering.
        2. To use a tool, output exactly: CALL: tool_name(arg='val')
        3. If a tool fails (e.g. File Not Found), do NOT repeat the same call. Try listing the directory first.
        4. When you have enough info, provide your final response WITHOUT the 'CALL:' prefix.
        """
        
        max_iterations = 5
        iteration = 0
        
        while iteration < max_iterations:
            iteration += 1
            response = self._call_ollama(full_prompt, input_data.model)
            
            # Check for tool call in the response
            if "CALL:" in response:
                # Extract the line containing the tool call
                lines = response.split('\n')
                tool_call_line = next((l for l in lines if "CALL:" in l), "")
                
                tool_result = self._execute_tool_call(tool_call_line)
                
                # Update prompt with tool output for the next turn
                full_prompt += f"\n{response}\nTOOL_RESULT: {tool_result}\n"
                print(f"[{self.name}] Tool Result: {str(tool_result)[:100]}...")
            else:
                # No more tool calls, return final response
                return response
                
        return "Error: Maximum tool iterations reached without final answer."

    def _log_to_vault(self, content: str, input_data: AgentInput):
        """Standardized vault logging."""
        if not self.vault_dir: return
        self.vault_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        log_file = self.vault_dir / f"{self.name}_{timestamp}.md"
        vault_content = f"# {self.name} Execution Result\nDate: {timestamp}\nModel: {input_data.model}\n\n## Input Task\n{input_data.task}\n\n## Response\n{content}\n"
        try:
            with open(log_file, 'w', encoding='utf-8') as f: f.write(vault_content)
        except Exception as e: print(f"[{self.name}] Failed to log to vault: {e}")

    @abstractmethod
    def run(self, input_data: AgentInput) -> AgentOutput:
        pass
