import os
import subprocess
import shlex
import sys
from pathlib import Path
from typing import Dict, Any, Callable

# Add project root to sys.path to allow importing config
sys.path.append(str(Path(__file__).resolve().parent.parent))

try:
    from config import TRUSTED_DIRECTORIES, PROJECT_ROOT, VAULT_ROOT
except ImportError:
    # Fallback if config is not found or TRUSTED_DIRECTORIES is missing
    PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    VAULT_ROOT = os.path.expanduser("~/.jarvis/vault")
    TRUSTED_DIRECTORIES = [os.getcwd(), os.path.expanduser("~/.jarvis"), PROJECT_ROOT, VAULT_ROOT]

class Tool:
    def __init__(self, name: str, func: Callable, description: str):
        self.name = name
        self.func = func
        self.description = description

    def execute(self, **kwargs) -> str:
        try:
            return self.func(**kwargs)
        except Exception as e:
            return f"Error executing tool {self.name}: {str(e)}"

# --- TOOL FUNCTIONS ---

def _normalize_path(path: str) -> str:
    """Fixes common LLM path hallucinations and expands ~."""
    # Expand ~ to home directory
    path = os.path.expanduser(path)
    
    # Convert hallucinated 'home/jarvis' or 'Users/Researcher' to real paths
    path = path.replace("/home/jarvis/codebase", PROJECT_ROOT)
    path = path.replace("/home/jarvis", PROJECT_ROOT)
    path = path.replace("/Users/Researcher/Documents/Obsidian/Vaults/Jarvis", VAULT_ROOT)
    return path

def is_trusted_path(path: str) -> bool:
    """Checks if a path is within the TRUSTED_DIRECTORIES."""
    path = _normalize_path(path)
    try:
        abs_path = os.path.abspath(path)
        for trusted_dir in TRUSTED_DIRECTORIES:
            abs_trusted = os.path.abspath(trusted_dir)
            if abs_path.startswith(abs_trusted):
                return True
    except:
        pass
    return False

def read_file(path: str, start_line: Any = 1, end_line: Any = None) -> str:
    """Reads a file, optionally within a line range."""
    path = _normalize_path(path)
    p = Path(path)
    if not p.exists(): return f"Error: File {path} does not exist."
    try:
        # Cast to int to prevent "str - int" errors from LLM input
        start = int(start_line)
        with open(p, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            if end_line is None or str(end_line).lower() == 'none':
                end = len(lines)
            else:
                end = int(end_line)
            return "".join(lines[start-1:end])
    except Exception as e:
        return f"Error reading file: {str(e)}"

def write_file(path: str, content: str) -> str:
    """Writes or overwrites a file."""
    path = _normalize_path(path)
    
    if not is_trusted_path(path):
        return f"Error: Path {path} is not in a trusted directory. Modifications are restricted."
        
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    try:
        with open(p, 'w', encoding='utf-8') as f:
            f.write(content)
        return f"Successfully wrote to {path}"
    except Exception as e:
        return str(e)

def list_dir(path: str = ".") -> str:
    """Lists files in a directory."""
    path = _normalize_path(path)
    try:
        # Use absolute path if listing home/jarvis to be safe
        files = os.listdir(path)
        return "\n".join(files)
    except Exception as e:
        return str(e)

def run_command(command: str) -> str:
    """Runs a shell command safely, ensuring the current venv is used."""
    # Preflight Check (OpenClaw-inspired)
    # Check for shell variable bleed in script execution
    # e.g. python -c "import os; print($VAR)" instead of os.environ.get('VAR')
    if "python" in command and "$" in command:
        if re.search(r'python.*[\'"].*?\$[A-Z_]+.*?[\'"]', command):
            return "Error: Shell variable detected inside Python command string. In Python, use `os.environ.get('VAR')` instead of raw $VAR to avoid shell bleed."

    # Basic safety for destructive commands
    destructive_keywords = ["rm ", "mv ", "cp ", "chmod ", "chown ", "wget ", "curl "]
    if any(keyword in command for keyword in destructive_keywords):
        # Additional check: only allow if we can reasonably verify it's not affecting root or sensitive areas
        if " /" in command or " ../" in command:
            # Check if any path in the command is trusted?
            # For now, let's just warn that destructive commands are risky.
            pass

    # Ensure 'python' points to the venv python
    venv_python = os.path.join(PROJECT_ROOT, "venv/bin/python")
    if "python " in command:
        command = command.replace("python ", f"{venv_python} ")
    elif command.strip() == "python":
        command = venv_python

    try:
        result = subprocess.run(
            command, shell=True, capture_output=True, text=True, timeout=60
        )
        output = result.stdout + result.stderr
        return output if output else "Command executed with no output."
    except subprocess.TimeoutExpired:
        return "Error: Command timed out."
    except Exception as e:
        return str(e)

def grep_search(pattern: str, path: str = ".") -> str:
    """Searches for a pattern in files (using ripgrep or grep)."""
    path = _normalize_path(path)
    # Prefer ripgrep if available, else grep
    cmd = f"grep -rnE {shlex.quote(pattern)} {shlex.quote(path)}"
    return run_command(cmd)

def find_files(pattern: str, path: str = ".") -> str:
    """Finds files matching a glob pattern."""
    path = _normalize_path(path)
    try:
        from pathlib import Path
        root = Path(path)
        matches = list(root.rglob(pattern))
        if not matches:
            return f"No files found matching '{pattern}' in {path}"
        return "\n".join([str(m) for m in matches])
    except Exception as e:
        return str(e)

def patch_file(path: str, search: str, replace: str) -> str:
    """
    Surgically replaces a block of text in a file. 
    Use this for large files to avoid rewriting the whole thing.
    Args: path, search, replace
    """
    path = _normalize_path(path)
    if not is_trusted_path(path):
        return f"Error: Path {path} is not in a trusted directory."
        
    p = Path(path)
    if not p.exists():
        return f"Error: File {path} does not exist."
        
    try:
        content = p.read_text(encoding='utf-8')
        if search not in content:
            # Fallback: basic fuzzy search (strip whitespace)
            if search.strip() in content.replace("    ", " ").replace("\t", " "):
                 # Still not perfect, but LLMs often hallucinate exact spacing
                 pass
            return f"Error: The block to replace was not found exactly in {path}. Check spacing and indentation."
        
        new_content = content.replace(search, replace, 1) # Replace only first occurrence
        p.write_text(new_content, encoding='utf-8')
        return f"Successfully patched {path}"
    except Exception as e:
        return f"Error patching file: {str(e)}"

# --- REGISTRY ---

def get_default_tools() -> Dict[str, Tool]:
    return {
        "read_file": Tool("read_file", read_file, "Read a file. Args: path, start_line, end_line"),
        "write_file": Tool("write_file", write_file, "Write content to a file. Args: path, content"),
        "patch_file": Tool("patch_file", patch_file, "Replace a block of text in a file. Args: path, search, replace"),
        "list_dir": Tool("list_dir", list_dir, "List files in a directory. Args: path"),
        "run_command": Tool("run_command", run_command, "Run a shell command. Args: command"),
        "grep_search": Tool("grep_search", grep_search, "Search for a pattern in files. Args: pattern, path"),
        "find_files": Tool("find_files", find_files, "Find files by name pattern. Args: pattern, path")
    }
