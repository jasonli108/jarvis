import os
import sys
import subprocess
import re
import requests
from pathlib import Path
from typing import Dict, Any, List

# Add project root to sys.path to allow importing base_agent
sys.path.append(str(Path(__file__).resolve().parent.parent.parent))

from agents.base_agent import BaseAgent, AgentInput, AgentOutput

class DoctorAgent(BaseAgent):
    def __init__(self):
        super().__init__(name="Doctor")

    def run(self, input_data: AgentInput) -> AgentOutput:
        results = []
        
        # 1. Check Configuration
        results.append(self._check_config())
        
        # 2. Check Environment & API Keys
        results.append(self._check_env())
        
        # 3. Check Connectivity (Ollama / Providers)
        results.append(self._check_connectivity())
        
        # 4. Check Safety & Permissions
        results.append(self._check_safety())

        # 5. Check Vault
        results.append(self._check_vault())

        content = "\n\n".join(results)
        self._log_to_vault(content, input_data)
        
        return AgentOutput(agent_name=self.name, content=content)

    def _check_config(self) -> str:
        report = "### 🛠 Configuration Check\n"
        # Find PROJECT_ROOT relative to this file
        project_root = Path(__file__).resolve().parent.parent.parent
        config_path = project_root / "config.py"
        if config_path.exists():
            report += f"✅ `config.py` found at `{config_path}`.\n"
            try:
                # We need to ensure we can import config
                sys.path.append(str(config_path.parent))
                from config import PROJECT_ROOT, VAULT_ROOT, TRUSTED_DIRECTORIES, AGENT_MODELS
                report += f"✅ `TRUSTED_DIRECTORIES` defined ({len(TRUSTED_DIRECTORIES)} entries).\n"
                report += f"✅ `AGENT_MODELS` defined ({len(AGENT_MODELS)} agents configured).\n"
            except Exception as e:
                report += f"❌ Error importing from `config.py`: {e}\n"
        else:
            report += "❌ `config.py` NOT found!\n"
        return report

    def _check_env(self) -> str:
        report = "### 🔐 Environment Check\n"
        project_root = Path(__file__).resolve().parent.parent.parent
        env_path = project_root / ".env"
        if env_path.exists():
            report += f"✅ `.env` file found at `{env_path}`.\n"
            keys = ["NVIDIA_API_KEY", "MOONSHOTAI_API_KEY", "OPENAI_API_KEY"]
            for key in keys:
                if os.getenv(key):
                    report += f"✅ `{key}` is set.\n"
                else:
                    report += f"⚠️ `{key}` is NOT set (some agents may fail).\n"
        else:
            report += "❌ `.env` file NOT found!\n"
        return report

    def _check_connectivity(self) -> str:
        report = "### 🌐 Connectivity Check\n"
        # Check Ollama
        try:
            resp = requests.get("http://localhost:11434/api/tags", timeout=5)
            if resp.status_code == 200:
                models = [m['name'] for m in resp.json().get('models', [])]
                report += f"✅ Ollama is running (available: {', '.join(models[:5])}...)\n"
            else:
                report += f"⚠️ Ollama returned status {resp.status_code}.\n"
        except:
            report += "⚠️ Ollama is NOT reachable on localhost:11434.\n"
        
        # Check NVIDIA Endpoint (ping-like check)
        if os.getenv("NVIDIA_API_KEY"):
            try:
                # Basic check using requests instead of langchain to be lightweight
                headers = {"Authorization": f"Bearer {os.getenv('NVIDIA_API_KEY')}"}
                resp = requests.get("https://integrate.api.nvidia.com/v1/models", headers=headers, timeout=10)
                if resp.status_code == 200:
                    report += "✅ NVIDIA AI Foundation Endpoints reachable.\n"
                else:
                    report += f"⚠️ NVIDIA API returned status {resp.status_code}.\n"
            except Exception as e:
                report += f"⚠️ Connectivity check to NVIDIA failed: {e}\n"
        
        return report

    def _check_safety(self) -> str:
        report = "### 🛡 Safety Check\n"
        cwd = os.getcwd()
        try:
            import config
            if any(cwd.startswith(os.path.abspath(td)) for td in config.TRUSTED_DIRECTORIES):
                report += f"✅ Current directory `{cwd}` is TRUSTED.\n"
            else:
                report += f"⚠️ Current directory `{cwd}` is NOT in TRUSTED_DIRECTORIES.\n"
        except:
            report += "⚠️ Could not verify TRUSTED_DIRECTORIES.\n"
            
        # Check for venv
        if sys.prefix != sys.base_prefix:
            report += f"✅ Running inside a virtual environment: `{sys.prefix}`\n"
        else:
            report += "⚠️ NOT running inside a virtual environment!\n"
            
        return report

    def _check_vault(self) -> str:
        report = "### 📚 Vault Check\n"
        try:
            from config import VAULT_ROOT
            vault_path = Path(VAULT_ROOT)
        except ImportError:
            vault_path = Path(os.path.expanduser("~/.jarvis/vault"))
            
        if vault_path.exists():
            report += f"✅ Vault found at `{vault_path}`.\n"
            data_dir = vault_path / "Jarvis_Agent_Data"
            if data_dir.exists():
                report += f"✅ `Jarvis_Agent_Data` directory exists at `{data_dir}`.\n"
            else:
                report += f"⚠️ `Jarvis_Agent_Data` directory missing at `{data_dir}` (logs will create it).\n"
        else:
            report += f"❌ Vault NOT found at `{vault_path}`!\n"
        return report

def preflight_check(command: str) -> Dict[str, Any]:
    """
    OpenClaw-inspired preflight check for shell commands.
    Catches common LLM errors (e.g. shell variable bleed into scripts).
    """
    warnings = []
    
    # Check for shell variable bleed in script execution
    # e.g. python -c "import os; print($VAR)" instead of os.environ.get('VAR')
    if "python" in command and "$" in command:
        # Very crude check for shell var bleed
        if re.search(r'python.*[\'"].*?\$[A-Z_]+.*?[\'"]', command):
            warnings.append("⚠️ Shell variable detected inside Python command string. In Python, use `os.environ.get('VAR')`.")
            
    # Check for risky commands
    risky = ["rm -rf /", "chmod 777", "> /etc/", "mv / ", "cp / "]
    for r in risky:
        if r in command:
            warnings.append(f"🚨 CRITICAL: Command contains risky pattern '{r}'.")
            
    return {
        "command": command,
        "safe": len(warnings) == 0,
        "warnings": warnings
    }
