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
    "reasoning_budget": 8192,
    "enable_thinking": True,
}

MOONSHOTAI_KIMI_K2_THINKING_CONFIG = {
    "type": "moonshotai",
    "model": "moonshotai/kimi-k2-thinking",
    "temperature": 1.0,
    "top_p": 0.9,
    "max_tokens": 16384,
    "reasoning_budget": 8192,
    "enable_thinking": True,
}

# Example for OpenAI-compatible endpoints (Groq, vLLM, OpenRouter, etc.)
# Requires OPENAI_API_KEY in your .env file
OPENAI_COMPATIBLE_EXAMPLE = {
    "type": "openai",
    "url": "https://api.groq.com/openai/v1/chat/completions",
    "model": "llama-3.3-70b-versatile",
    "prompt": "You are a specialized Jarvis agent. Be concise and technical.",
    "temperature": 0.7,
    "max_tokens": 4096,
}

# Example for a custom/remote Ollama URL
OLLAMA_REMOTE_EXAMPLE = {
    "type": "ollama",
    "url": "http://192.168.1.100:11434/api/generate",
    "model": "deepseek-r1:14b",
    "prompt": "You are a local helper agent. Focus on precision.",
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
    "doctor": NVIDIA_CONFIG,
    "codebase_investigator": MOONSHOTAI_KIMI_K2_THINKING_CONFIG,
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
