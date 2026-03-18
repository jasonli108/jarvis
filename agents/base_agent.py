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
    from config import get_model_config, VAULT_ROOT
except ImportError:
    # Fallback if config is not found
    def get_model_config(name):
        return {"type": "ollama", "model": "llama3.2:latest"}
    VAULT_ROOT = os.path.expanduser("~/.jarvis/vault")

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
    active_skills: List[str] = Field(default_factory=list) # Skills to inject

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
        if vault_dir:
            self.vault_dir = Path(vault_dir)
        else:
            # Use global VAULT_ROOT if provided by config
            self.vault_dir = Path(VAULT_ROOT) / "Jarvis_Agent_Data" / self.name.lower()
        self.ollama_url = "http://localhost:11434/api/generate"
        self.tools = get_default_tools()
        self._last_reasoning = ""
        self._last_tool_call = "" # Loop detection

    def _clean_content(self, text: str) -> str:
        """Removes internal model tags and tool call markers from display output."""
        # Remove tags like <|...|>
        text = re.sub(r'<\|.*?\|>', '', text)
        # Remove tool call lines: 'CALL: tool(args)' or 'functions.agent(args)'
        text = re.sub(r'CALL:.*?\n', '', text)
        text = re.sub(r'functions\.\w+:.*?\n', '', text)
        return text.strip()

    def _extract_tool_calls(self, text: str) -> List[str]:
        """Extracts ALL tool calls from LLM response."""
        # Find all occurrences of CALL: tool_name(...)
        return re.findall(r"CALL:\s*\w+\(.*?\)", text)

    def _call_llm(self, prompt: str, model_override: Optional[str] = None) -> str:
        """Determines which LLM to call based on config or override."""
        config = get_model_config(self.name)
        
        # Merge custom prompt if provided in config
        custom_system_prompt = config.get("prompt", "")
        if custom_system_prompt:
            prompt = f"SYSTEM: {custom_system_prompt}\n\n{prompt}"
        
        if config["type"] == "nvidia":
            return self._call_nvidia(prompt, config)
        elif config["type"] == "moonshotai":
            return self._call_moonshotai(prompt, config)
        elif config["type"] == "openai":
            model = model_override or config.get("model")
            url = config.get("url")
            return self._call_openai(prompt, model, url, config)
        else:
            model = model_override or config.get("model", "llama3.2:latest")
            url = config.get("url", self.ollama_url)
            return self._call_ollama(prompt, model, url)

    def _call_openai(self, prompt: str, model: str, url: str, config: Dict[str, Any]) -> str:
        """Calls an OpenAI-compatible /v1/chat/completions endpoint."""
        api_key = os.getenv("OPENAI_API_KEY", "no-key")
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        
        # Split prompt if it contains SYSTEM: prefix
        messages = []
        if "SYSTEM:" in prompt and "\n\nUSER:" in prompt:
            parts = prompt.split("\n\nUSER:", 1)
            system_part = parts[0].replace("SYSTEM:", "").strip()
            user_part = parts[1].strip()
            messages = [
                {"role": "system", "content": system_part},
                {"role": "user", "content": user_part}
            ]
        elif "SYSTEM:" in prompt and "\n\nGLOBAL ENVIRONMENT:" in prompt:
             # Planning mode format
            parts = prompt.split("\n\nGLOBAL ENVIRONMENT:", 1)
            system_part = parts[0].replace("SYSTEM:", "").strip()
            user_part = "GLOBAL ENVIRONMENT:" + parts[1].strip()
            messages = [
                {"role": "system", "content": system_part},
                {"role": "user", "content": user_part}
            ]
        else:
            messages = [{"role": "user", "content": prompt}]
            
        payload = {
            "model": model,
            "messages": messages,
            "temperature": config.get("temperature", 0.7),
            "max_tokens": config.get("max_tokens", 4096)
        }
        
        try:
            response = requests.post(url, json=payload, headers=headers, timeout=120)
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"]
        except Exception as e:
            return f"Error calling OpenAI-compatible model at {url}: {str(e)}"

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
            
            # Use streaming to keep connection alive and prevent 504 Gateway Timeout
            for chunk in client.stream(messages):
                # Handle reasoning content
                if hasattr(chunk, 'additional_kwargs') and "reasoning_content" in chunk.additional_kwargs:
                    full_reasoning += chunk.additional_kwargs["reasoning_content"]
                
                # Handle actual content (defensive)
                if chunk.content:
                    if isinstance(chunk.content, str):
                        full_content += chunk.content
                    elif isinstance(chunk.content, list):
                        for part in chunk.content:
                            if isinstance(part, dict) and 'text' in part:
                                full_content += part['text']
                            elif isinstance(part, str):
                                full_content += part
            
            # Log reasoning for debugging
            if full_reasoning:
                log_path = Path.home() / ".jarvis/jarvis_reasoning.log"
                log_path.parent.mkdir(parents=True, exist_ok=True)
                with open(log_path, "a") as f:
                    f.write(f"\n--- {self.name} Reasoning ---\n{full_reasoning}\n")

            self._last_reasoning = full_reasoning
            if not full_content:
                if full_reasoning:
                    # Fallback: sometimes the model puts its whole answer in reasoning
                    # or reasoning contains the actual useful output.
                    # Strip the <think> tag if it's there
                    clean_reasoning = re.sub(r'<think>.*?</think>', '', full_reasoning, flags=re.DOTALL)
                    if clean_reasoning.strip():
                        return clean_reasoning.strip()
                    return full_reasoning.strip()
                return "Error: No response content from NVIDIA model."
            
            return full_content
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
            
            for chunk in client.stream(messages):
                if hasattr(chunk, 'additional_kwargs') and "reasoning_content" in chunk.additional_kwargs:
                    full_reasoning += chunk.additional_kwargs["reasoning_content"]
                
                if chunk.content:
                    if isinstance(chunk.content, str):
                        full_content += chunk.content
                    elif isinstance(chunk.content, list):
                        for part in chunk.content:
                            if isinstance(part, dict) and 'text' in part:
                                full_content += part['text']
                            elif isinstance(part, str):
                                full_content += part

            if full_reasoning:
                log_path = Path.home() / ".jarvis/jarvis_reasoning.log"
                log_path.parent.mkdir(parents=True, exist_ok=True)
                with open(log_path, "a") as f:
                    f.write(f"\n--- {self.name} (Moonshot) Reasoning ---\n{full_reasoning}\n")

            self._last_reasoning = full_reasoning
            if not full_content:
                if full_reasoning:
                    # Strip <think> tag if present
                    clean_reasoning = re.sub(r'<think>.*?</think>', '', full_reasoning, flags=re.DOTALL)
                    if clean_reasoning.strip():
                        return clean_reasoning.strip()
                    return full_reasoning.strip()
                return "Error: No response content from MoonshotAI model."
            
            return full_content
        except ImportError:
            return "Error: langchain_nvidia_ai_endpoints not installed."
        except Exception as e:
            return f"Error calling MoonshotAI: {str(e)}"

    def _call_ollama(self, prompt: str, model: str, url: Optional[str] = None) -> str:
        """Internal helper for Ollama or generic HTTP generate API calls."""
        target_url = url or self.ollama_url
        payload = {
            "model": model, 
            "prompt": prompt, 
            "stream": False,
            "options": {"num_ctx": 8192, "num_predict": 4096, "temperature": 0.1}
        }
        try:
            response = requests.post(target_url, json=payload, timeout=120)
            response.raise_for_status()
            return response.json().get("response", "Error: No response from model.")
        except requests.exceptions.ConnectionError:
            return f"Error: Could not connect to {target_url}"
        except Exception as e:
            return f"Error calling model at {target_url}: {str(e)}"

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
        """Runs an agent with a parallel tool-calling loop."""
        import os
        from concurrent.futures import ThreadPoolExecutor
        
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
        - Obsidian Vault: {VAULT_ROOT}
        - Trusted Directories (Write Access): {trusted_str}
        - Current OS: Linux
        """
        
        skills_context = ""
        if hasattr(input_data, 'active_skills') and input_data.active_skills:
            skills_context = "\nACTIVE SKILLS (Expert Instructions):\n"
            for skill in input_data.active_skills:
                try:
                    from config import PROJECT_ROOT
                    skill_path = Path(PROJECT_ROOT) / "skills" / skill / "SKILL.md"
                except ImportError:
                    skill_path = Path(__file__).resolve().parent.parent / "skills" / skill / "SKILL.md"
                
                if skill_path.exists():
                    skills_context += f"\n--- {skill.upper()} SKILL ---\n"
                    try:
                        skills_context += skill_path.read_text(encoding='utf-8')
                    except Exception as e:
                        skills_context += f"Error reading skill: {e}\n"
        
        full_prompt = f"SYSTEM: {system_prompt}\n{skills_context}\n{env_context}\n\nUSER: {input_data.task}\n\nAvailable Tools:\n"
        for t in self.tools.values():
            full_prompt += f"- {t.name}: {t.description}\n"
        
        full_prompt += """
        INSTRUCTIONS:
        1. Use tools to gather information before answering.
        2. To use a tool, output exactly: CALL: tool_name(arg='val')
        3. EFFICIENT EXECUTION: You can output MULTIPLE tool calls in one turn (one per line).
           Example:
           CALL: read_file(path='a.py')
           CALL: read_file(path='b.py')
        4. If a tool fails (e.g. File Not Found), do NOT repeat the same call. Try listing the directory first.
        5. When you have enough info, provide your final response WITHOUT the 'CALL:' prefix.
        """
        
        max_iterations = 10
        iteration = 0
        self._last_tool_call = "" # Loop detection (basic check for single-call loops)
        
        while iteration < max_iterations:
            iteration += 1
            response = self._call_llm(full_prompt, input_data.model)
            
            tool_calls = self._extract_tool_calls(response)
            
            if tool_calls:
                # Deduplicate and check for basic single-call loop
                unique_calls = list(dict.fromkeys(tool_calls))
                if len(unique_calls) == 1 and unique_calls[0] == self._last_tool_call:
                    full_prompt += f"\nERROR: You just called '{unique_calls[0]}'. DO NOT repeat the same call.\n"
                    continue
                
                self._last_tool_call = unique_calls[0]
                
                # Execute in parallel
                with ThreadPoolExecutor(max_workers=min(len(unique_calls), 5)) as executor:
                    # Submit all tasks
                    futures = {executor.submit(self._execute_tool_call, call): call for call in unique_calls}
                    
                    results_block = f"\n{response}\n"
                    for future in futures:
                        call = futures[future]
                        display_name = call.replace('CALL:', '').strip()
                        if len(display_name) > 80: display_name = display_name[:80] + "..."
                        
                        sys.__stderr__.write(f"\n\033[1;33m➲ {self.name} calling:\033[0m \033[36m{display_name}\033[0m\n")
                        sys.__stderr__.flush()
                        
                        try:
                            tool_result = future.result()
                            # Clean up long outputs for the prompt but log them to vault later?
                            # For now, just include them.
                            results_block += f"TOOL_RESULT ({call.strip()}): {tool_result}\n"
                        except Exception as e:
                            results_block += f"TOOL_RESULT ({call.strip()}): Error: {str(e)}\n"
                
                full_prompt += results_block
            else:
                # No more tool calls, return final response
                return self._clean_content(response)
                
        return "Error: Maximum tool iterations reached without final answer."
                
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
