import os

from dotenv import load_dotenv
from langchain_nvidia_ai_endpoints import ChatNVIDIA

load_dotenv()

# Model configurations for each agent
# Supported types: "ollama", "nvidia"

NVIDIA_CONFIG = {
    "type": "nvidia",
    "model": "nvidia/nemotron-3-super-120b-a12b",
    "temperature": 1.0,
    "top_p": 0.95,
    "max_tokens": 16384,
    "reasoning_budget": 16384,
    "enable_thinking": True,
}

MOONSHOTAI_KIMI_K2_THINKING_CONFIG = {
    "type": "moonshotai",
    "model": "moonshotai/kimi-k2-thinking",
    "temperature": 1.0,
    "top_p": 0.9,
    "max_tokens": 16384,
    "reasoning_budget": 16384,
    "enable_thinking": True,
}

AGENT_MODELS = {
    "default": NVIDIA_CONFIG,
    "thinker": MOONSHOTAI_KIMI_K2_THINKING_CONFIG,
    "jarvis": NVIDIA_CONFIG,
    "memory": NVIDIA_CONFIG,
    "coder": NVIDIA_CONFIG,
    "researcher": MOONSHOTAI_KIMI_K2_THINKING_CONFIG,
    "extractor": NVIDIA_CONFIG,
    "creator": NVIDIA_CONFIG,
    "validator": NVIDIA_CONFIG,
    "librarian": NVIDIA_CONFIG,
}

# Safety: Only allow modifications within these directories
TRUSTED_DIRECTORIES = [
    "/home/yuheng108/CS/jarvis",
    "/home/yuheng108/myNotes/personal_notes",
    "/tmp"
]

def get_model_config(agent_name: str):
    """Retrieves model configuration for a given agent name."""
    return AGENT_MODELS.get(agent_name.lower(), AGENT_MODELS["default"])
