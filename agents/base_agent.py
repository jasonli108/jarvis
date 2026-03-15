import sys
import os
import re
import warnings
from pathlib import Path

# Aggressively suppress specific LangChain and NVIDIA warnings
warnings.filterwarnings("ignore", category=UserWarning, module="langchain_nvidia_ai_endpoints")
warnings.filterwarnings("ignore", message=".*reasoning_budget.*")
warnings.filterwarnings("ignore", message=".*chat_template_kwargs.*")
warnings.filterwarnings("ignore", message=".*Found .* in available_models, but type is unknown.*")

# Add project root to sys.path to allow importing config
sys.path.append(str(Path(__file__).resolve().parent.parent))

try:
    from config import get_model_config
except ImportError:
    # Fallback if config is not found
    def get_model_config(name):
        return {"type": "ollama", "model": "llama3.2:latest"}

from abc import ABC, abstractmethod
from typing import Optional, Any, Dict, List
from datetime import datetime
import json
import requests
from pydantic import BaseModel, Field
from .tools import get_default_tools, Tool

class AgentInput(BaseModel):
    """Standardized input for all agents."""
    task: str
    context: Optional[Dict[str, Any]] = Field(default_factory=dict)
    model: Optional[str] = None # Now optional, will use config if None

class AgentOutput(BaseModel):
    """Standardized output for all agents."""
    agent_name: str
    content: str
    reasoning: Optional[str] = None # Capture reasoning for logging
    success: bool = True
    error: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.now)

class BaseAgent(ABC):
    """
    Standardized Base Class for Jarvis Agents.
    Now with Tool Calling and Multi-Model support.
    """
    def __init__(self, name: str, vault_dir: Optional[str] = None):
        self.name = name
        self.vault_dir = Path(vault_dir) if vault_dir else None
        self.ollama_url = "http://localhost:11434/api/generate"
        self.tools = get_default_tools()
        self._last_reasoning = ""

    def _clean_content(self, text: str) -> str:
        """Removes internal model tags and tool call markers from display output."""
        # Remove tags like <|...|>
        text = re.sub(r'<\|.*?\|>', '', text)
        # Remove tool call lines if they accidentally leaked into final response
        text = re.sub(r'CALL:.*?\n', '', text)
        return text.strip()

    def _call_llm(self, prompt: str, model_override: Optional[str] = None) -> str:
        """Determines which LLM to call based on config or override."""
        config = get_model_config(self.name)
        
        if config["type"] == "nvidia":
            return self._call_nvidia(prompt, config)
        elif config["type"] == "moonshotai":
            return self._call_moonshotai(prompt, config)
        else:
            model = model_override or config.get("model", "llama3.2:latest")
            return self._call_ollama(prompt, model)

    def _call_nvidia(self, prompt: str, config: Dict[str, Any]) -> str:
        """Calls NVIDIA AI Foundation Endpoints via LangChain."""
        try:
            from langchain_nvidia_ai_endpoints import ChatNVIDIA
            
            api_key = os.getenv("NVIDIA_API_KEY")
            if not api_key:
                return "Error: NVIDIA_API_KEY not found in environment."

            client = ChatNVIDIA(
                model=config.get("model"),
                api_key=api_key,
                temperature=config.get("temperature", 1.0),
                top_p=config.get("top_p", 0.95),
                max_tokens=config.get("max_tokens", 16384),
                reasoning_budget=config.get("reasoning_budget", 16384),
                chat_template_kwargs={"enable_thinking": config.get("enable_thinking", True)},
            )

            messages = [{"role": "user", "content": prompt}]
            
            full_content = ""
            full_reasoning = ""
            
            # Internal capture without live terminal output
            for chunk in client.stream(messages):
                if chunk.additional_kwargs and "reasoning_content" in chunk.additional_kwargs:
                    full_reasoning += chunk.additional_kwargs["reasoning_content"]
                
                if chunk.content:
                    full_content += chunk.content

            self._last_reasoning = full_reasoning
            return full_content or "Error: No response from NVIDIA model."

        except ImportError:
            return "Error: langchain_nvidia_ai_endpoints not installed."
        except Exception as e:
            return f"Error calling NVIDIA: {str(e)}"

    def _call_moonshotai(self, prompt: str, config: Dict[str, Any]) -> str:
        """Calls MoonshotAI (Kimi-K2) via NVIDIA AI Foundation Endpoints."""
        try:
            from langchain_nvidia_ai_endpoints import ChatNVIDIA
            
            api_key = os.getenv("MOONSHOTAI_API_KEY")
            if not api_key:
                return "Error: MOONSHOTAI_API_KEY not found in environment."

            client = ChatNVIDIA(
                model=config.get("model"),
                api_key=api_key,
                temperature=config.get("temperature", 1.0),
                top_p=config.get("top_p", 0.9),
                max_tokens=config.get("max_tokens", 16384),
                reasoning_budget=config.get("reasoning_budget", 16384),
                chat_template_kwargs={"enable_thinking": config.get("enable_thinking", True)},
            )

            messages = [{"role": "user", "content": prompt}]
            
            full_content = ""
            full_reasoning = ""
            
            # Internal capture without live terminal output
            for chunk in client.stream(messages):
                if chunk.additional_kwargs and "reasoning_content" in chunk.additional_kwargs:
                    full_reasoning += chunk.additional_kwargs["reasoning_content"]
                
                if chunk.content:
                    full_content += chunk.content

            self._last_reasoning = full_reasoning
            return full_content or "Error: No response from MoonshotAI model."

        except ImportError:
            return "Error: langchain_nvidia_ai_endpoints not installed."
        except Exception as e:
            return f"Error calling MoonshotAI: {str(e)}"

    def _call_ollama(self, prompt: str, model: str) -> str:
        """Internal helper for Ollama API calls with increased limits."""
        payload = {
            "model": model, 
            "prompt": prompt, 
            "stream": False,
            "options": {
                "num_ctx": 8192,
                "num_predict": 4096,
                "temperature": 0.1
            }
        }
        try:
            response = requests.post(self.ollama_url, json=payload, timeout=120)
            response.raise_for_status()
            return response.json().get("response", "Error: No response from Ollama.")
        except requests.exceptions.ConnectionError:
            return f"Error: Could not connect to Ollama on {self.ollama_url}"
        except Exception as e:
            return f"Error calling Ollama: {str(e)}"

    def _execute_tool_call(self, tool_call_str: str) -> str:
        """Parses and executes a tool call like CALL: read_file(path='main.py')"""
        try:
            match = re.match(r"CALL:\s*(\w+)\((.*)\)", tool_call_str)
            if not match:
                return "Error: Invalid tool call format. Use CALL: tool_name(arg='val')"
            
            tool_name = match.group(1)
            args_str = match.group(2)
            
            kwargs = {}
            if args_str.strip():
                import ast
                try:
                    call_node = ast.parse(f"{tool_name}({args_str})").body[0].value
                    for keyword in call_node.keywords:
                        kwargs[keyword.arg] = ast.literal_eval(keyword.value)
                except:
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
        """Runs an agent with an iterative tool-calling loop."""
        import os
        cwd = os.getcwd()
        project_name = os.path.basename(cwd)
        try:
            current_files = ", ".join(os.listdir("."))
        except:
            current_files = "Could not list files."

        try:
            from config import TRUSTED_DIRECTORIES
            trusted_str = ", ".join(TRUSTED_DIRECTORIES)
        except:
            trusted_str = "Current directory only."

        env_context = f"""
        GLOBAL ENVIRONMENT:
        - Current Working Directory (CWD): {cwd}
        - Project Name: {project_name}
        - Files in CWD: {current_files}
        - Obsidian Vault: /home/yuheng108/myNotes/personal_notes
        - Trusted Directories (Write Access): {trusted_str}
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
            response = self._call_llm(full_prompt, input_data.model)
            
            if "CALL:" in response:
                lines = response.split('\n')
                tool_call_line = next((l for l in lines if "CALL:" in l), "")
                
                # Make tool call visible in console (use sys.__stderr__ to avoid status interference)
                sys.__stderr__.write(f"\n\033[1;33m➲ {self.name} calling:\033[0m \033[36m{tool_call_line.replace('CALL:', '').strip()}\033[0m\n")
                sys.__stderr__.flush()
                
                tool_result = self._execute_tool_call(tool_call_line)
                full_prompt += f"\n{response}\nTOOL_RESULT: {tool_result}\n"
            else:
                return self._clean_content(response)
                
        return "Error: Maximum tool iterations reached without final answer."

    def _log_to_vault(self, content: str, input_data: AgentInput):
        """Standardized vault logging including reasoning."""
        if not self.vault_dir: return
        self.vault_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        log_file = self.vault_dir / f"{self.name}_{timestamp}.md"
        
        config = get_model_config(self.name)
        model_name = input_data.model or config.get("model", "unknown")
        
        reasoning = getattr(self, "_last_reasoning", "")
        reasoning_section = f"\n## Reasoning\n{reasoning}\n" if reasoning else ""
        
        vault_content = f"# {self.name} Execution Result\nDate: {timestamp}\nModel: {model_name}\n\n## Input Task\n{input_data.task}\n{reasoning_section}\n## Response\n{content}\n"
        try:
            with open(log_file, 'w', encoding='utf-8') as f: f.write(vault_content)
            self._last_reasoning = ""
        except Exception as e: print(f"[{self.name}] Failed to log to vault: {e}")

    @abstractmethod
    def run(self, input_data: AgentInput) -> AgentOutput:
        pass
