import os
import sys
import json
import re
import datetime
import importlib.util
from pathlib import Path
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

# CLI and UI
import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.live import Live
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.text import Text
from rich.padding import Padding
from rich import print as rprint

# Add current dir to sys.path to allow imports
sys.path.append(str(Path(__file__).parent))

from agents.base_agent import AgentInput, AgentOutput
from agents.thinker_agent.agent import ThinkerAgent
from agents.memory_agent.agent import MemoryAgent

# Safety: Import trusted directories
try:
    from config import TRUSTED_DIRECTORIES, VAULT_ROOT
except ImportError:
    TRUSTED_DIRECTORIES = []
    VAULT_ROOT = os.path.expanduser("~/.jarvis/vault")

from prompt_toolkit import PromptSession
from prompt_toolkit.history import FileHistory
from prompt_toolkit.auto_suggest import AutoSuggestFromHistory

console = Console()
app = typer.Typer(help="Jarvis: A Multi-Agent Orchestrator inspired by OpenClaw.")

# Global session for history support
HISTORY_FILE = Path.home() / ".jarvis_history"
session = PromptSession(history=FileHistory(str(HISTORY_FILE)))

def check_directory_safety():
    """Checks if the current directory is trusted and prompts if not."""
    cwd = os.getcwd()
    is_trusted = False
    for td in TRUSTED_DIRECTORIES:
        if cwd.startswith(os.path.abspath(td)):
            is_trusted = True
            break
    
    if not is_trusted:
        console.print(Panel(f"[bold red]SAFETY ALERT:[/bold red] The current directory [yellow]{cwd}[/yellow] is NOT in the trusted list.", border_style="red", expand=True))
        confirm = typer.confirm("Do you want to trust this directory for this session? (Agents will have write access)")
        if confirm:
            TRUSTED_DIRECTORIES.append(cwd)
            console.print("[green]✓ Directory trusted for this session.[/green]")
        else:
            console.print("[yellow]! Proceeding in READ-ONLY mode for this directory.[/yellow]")

class SessionState(BaseModel):
    user_prompt: str
    master_plan: str = ""
    history: List[Dict[str, Any]] = Field(default_factory=list)
    compressed_history: str = ""
    is_complete: bool = False
    step_count: int = 0
    max_steps: int = 20

class JarvisOrchestrator:
    def __init__(self, agents_dir='agents', skills_dir='skills'):
        # Ensure agents_dir is absolute based on where orchestrator.py is located
        self.base_path = Path(__file__).parent.resolve()
        self.agents_dir = self.base_path / agents_dir
        self.skills_dir = self.base_path / skills_dir
        self.agents = {}
        self.skills = {}
        self.router = ThinkerAgent()
        self.memory = MemoryAgent()

    def discover_skills(self):
        """Discovers all available skills in the skills directory."""
        if not self.skills_dir.exists(): return
        for skill_path in self.skills_dir.iterdir():
            if skill_path.is_dir() and not skill_path.name.startswith(("_", "__")):
                skill_name = skill_path.name
                skill_file = skill_path / 'SKILL.md'
                if skill_file.exists():
                    # Just reading the first few lines for description
                    try:
                        content = skill_file.read_text(encoding='utf-8')
                        desc_match = re.search(r'description:\s*(.*)', content)
                        desc = desc_match.group(1).strip() if desc_match else "No description provided."
                        self.skills[skill_name] = {'description': desc, 'path': skill_file}
                    except:
                        pass

    def discover_agents(self):
        """Discovers all sub-agents in the agents directory."""
        for agent_path in self.agents_dir.iterdir():
            if agent_path.is_dir() and not agent_path.name.startswith(("_", "__")):
                agent_name = agent_path.name
                skill_file = agent_path / 'SKILL.md'
                agent_file = agent_path / 'agent.py'
                
                if skill_file.exists() and agent_file.exists():
                    with open(skill_file, 'r') as f:
                        skill_description = f.read().strip()
                    
                    self.agents[agent_name] = {
                        'skill': skill_description,
                        'module_path': agent_file
                    }

    def call_agent(self, agent_name: str, task: str, context: Optional[Dict[str, Any]] = None, active_skills: Optional[List[str]] = None) -> AgentOutput:
        """Calls an agent to perform a task."""
        if agent_name not in self.agents:
            return AgentOutput(agent_name=agent_name, content=f"Agent '{agent_name}' not found.", success=False)

        module_path = self.agents[agent_name]['module_path']
        spec = importlib.util.spec_from_file_location(agent_name, module_path)
        agent_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(agent_module)

        # All refactored agents now support class-based run via AgentInput
        # We'll try to instantiate the class if possible, or fall back to the run() function
        try:
            # Look for a class that ends with 'Agent' (e.g. CoderAgent)
            agent_class = None
            for attr in dir(agent_module):
                if attr.endswith("Agent") and attr != "BaseAgent" and attr != "ThinkerAgent":
                    agent_class = getattr(agent_module, attr)
                    break
            
            input_data = AgentInput(task=task, context=context or {}, active_skills=active_skills or [])
            if agent_class:
                agent_instance = agent_class()
                return agent_instance.run(input_data)
            else:
                # Fallback to module-level run function
                return agent_module.run(input_data)
        except Exception as e:
            # Ultimate fallback to task string if Pydantic model fails
            result_content = agent_module.run(task)
            return AgentOutput(agent_name=agent_name, content=result_content)

    def save_workspace_files(self, history: List[Dict[str, Any]]):
        """Saves code blocks to the ~/.jarvis/workspace/ folder."""
        workspace_dir = Path.home() / ".jarvis/workspace"
        workspace_dir.mkdir(parents=True, exist_ok=True)
        saved_files = []

        for entry in history:
            content = entry['result']
            # Improved regex to catch filenames in headers
            blocks = re.findall(r'##? ([\w\.-]+)\n```(?:python|markdown|html|css|js)?\n(.*?)\n```', content, re.DOTALL)
            
            if not blocks:
                # Fallback for generic blocks
                generic_py = re.findall(r'```python\n(.*?)\n```', content, re.DOTALL)
                if generic_py: blocks = [("implementation.py", generic_py[0])]

            for filename, code in blocks:
                filepath = workspace_dir / filename
                with open(filepath, 'w', encoding='utf-8') as f:
                    f.write(code.strip())
                saved_files.append(str(filepath))
        return saved_files

    def _extract_json(self, text: str) -> Optional[Dict[str, Any]]:
        """Robustly extracts JSON from text, even if wrapped in markdown or filler."""
        if not text:
            return None
            
        try:
            # 1. Try to find content between triple backticks
            md_match = re.search(r'```json\s*(.*?)\s*```', text, re.DOTALL)
            if md_match:
                content = md_match.group(1).strip()
            else:
                # 2. Try the first { to the last }
                json_match = re.search(r'(\{.*\})', text, re.DOTALL)
                if json_match:
                    content = json_match.group(1).strip()
                else:
                    content = text.strip()
            
            # 3. Pre-processing for common LLM JSON errors
            # Attempt basic repair for unescaped newlines in large strings
            fixed_content = ""
            in_string = False
            for i, char in enumerate(content):
                if char == '"' and (i == 0 or content[i-1] != '\\'):
                    in_string = not in_string
                if char == '\n' and in_string:
                    fixed_content += '\\n'
                else:
                    fixed_content += char
            
            # Remove trailing commas that break standard JSON
            fixed_content = re.sub(r',\s*([\]}])', r'\1', fixed_content)
            
            # Handle truncated responses: Balance braces
            open_braces = fixed_content.count('{')
            close_braces = fixed_content.count('}')
            if open_braces > close_braces:
                fixed_content += '}' * (open_braces - close_braces)
            
            try:
                return json.loads(fixed_content)
            except json.JSONDecodeError:
                # Last resort: try to find any valid JSON object within
                return None

        except Exception as e:
            # console.print(f"[dim red]JSON Extraction failed: {e}[/dim red]")
            return None

    def log_session(self, state: SessionState):
        """Logs the entire session to a Markdown file in the Obsidian vault."""
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        log_dir = Path(VAULT_ROOT) / "Jarvis_Agent_Data" / "orchestrator"
        log_dir.mkdir(parents=True, exist_ok=True)
        log_file = log_dir / f"Session_{timestamp}.md"
        
        log_content = f"# Jarvis Session: {timestamp}\n\n## User Prompt\n{state.user_prompt}\n\n"
        log_content += f"## Master Plan\n{state.master_plan}\n\n## History\n"
        for res in state.history:
            log_content += f"### Agent: {res['agent']}\n{res['result']}\n\n"
        
        with open(log_file, 'w', encoding='utf-8') as f:
            f.write(log_content)
        return log_file

@app.callback(invoke_without_command=True)
def main(ctx: typer.Context):
    """
    Jarvis: A Multi-Agent Orchestrator.
    If no command is provided, starts an interactive chat.
    """
    if ctx.invoked_subcommand is None:
        check_directory_safety() # Trigger safety check here
        console.print(Panel.fit("[bold blue]Jarvis Interactive Mode[/bold blue]\n[dim]Features: Up/Down for history, Ctrl+D to exit[/dim]", border_style="blue"))
        while True:
            try:
                task = session.prompt(
                    "jarvis > ",
                    auto_suggest=AutoSuggestFromHistory(),
                )
                if task.lower() in ["exit", "quit"]:
                    break
                if task.strip():
                    chat(task)
            except KeyboardInterrupt:
                continue
            except EOFError:
                break
        console.print("[bold yellow]Goodbye![/bold yellow]")

@app.command()
def doctor():
    """Run a system health check to ensure Jarvis is properly configured."""
    orchestrator = JarvisOrchestrator()
    orchestrator.discover_agents()
    
    if "doctor_agent" not in orchestrator.agents:
        console.print("[bold red]Error:[/bold red] DoctorAgent not found in agents directory.")
        return

    console.print(Panel("[bold blue]Jarvis Doctor[/bold blue]\n[italic]Running system health checks...[/italic]", border_style="blue"))
    
    with console.status("[bold green]Diagnosing...") as status:
        result = orchestrator.call_agent("doctor_agent", "Perform a full system health check.")
        status.stop()
        console.print(Panel(result.content, title="[bold green]Health Report[/bold green]", border_style="green", expand=True))

@app.command()
def chat(task: Optional[str] = typer.Argument(None, help="The task you want Jarvis to perform")):
    """Start a Jarvis session. Prompts for task if not provided."""
    if task is None:
        task = typer.prompt("What is the task for this session?")
        
    orchestrator = JarvisOrchestrator()
    orchestrator.discover_agents()
    orchestrator.discover_skills()
    state = SessionState(user_prompt=task)

    console.print(Panel(f"[bold blue]Jarvis Orchestrator[/bold blue]\n[italic]Task: {task}[/italic]", border_style="blue", expand=True))

    with console.status("[bold green]Thinking...") as status:
        # 1. Get Compressed History from Memory (Token Efficient)
        state.compressed_history = orchestrator.memory.get_compressed_context(task)

        # Phase 1: Planning
        try:
            current_files = ", ".join(os.listdir("."))
        except:
            current_files = "Unknown"
            
        plan_output = orchestrator.router.run(AgentInput(
            task=task, 
            context={
                "mode": "plan", 
                "current_files": current_files,
                "history": state.compressed_history
            }
        ))
        state.master_plan = plan_output.content
        
        status.stop()
        # Use Text() to prevent MarkupError from brackets in model output
        console.print(Panel(Text(state.master_plan), title="[bold green]Technical Strategy[/bold green]", border_style="green", expand=True))
        status.start()

        # Phase 2: Execution
        while not state.is_complete and state.step_count < state.max_steps:
            state.step_count += 1
            
            status.update(f"[bold yellow]Step {state.step_count}: Routing...")
            
            available_skills = ", ".join(orchestrator.skills.keys())
            available_agents = ", ".join(orchestrator.agents.keys())
            
            route_output = orchestrator.router.run(AgentInput(
                task=task,
                context={
                    "mode": "route",
                    "history": state.compressed_history,
                    "available_agents": available_agents,
                    "available_skills": available_skills,
                    "master_plan": state.master_plan
                }
            ))
            
            try:
                decision = orchestrator._extract_json(route_output.content)
                if not decision:
                    console.print(f"[bold red]Router Error:[/bold red] Model failed to provide valid JSON. Output: {route_output.content[:200]}...")
                    break
                
                next_agent = decision.get("next_agent", "finish")
                if next_agent.lower() == "finish":
                    state.is_complete = True
                    break
                
                selected_skills = decision.get("skills", [])
                skill_msg = f" with skills: {', '.join(selected_skills)}" if selected_skills else ""
                
                status.update(f"[bold cyan]Agent {next_agent} is working{skill_msg}...")
                result = orchestrator.call_agent(next_agent, decision.get("task_for_agent", ""), active_skills=selected_skills)
                
                # 2. Store result in Memory
                orchestrator.memory.store_observation(next_agent, decision.get("task_for_agent", ""), result.content)
                state.history.append({"agent": next_agent, "result": result.content})
                
                status.stop()
                # 3. Handle sophisticated summary display
                # Check for generated files (common in Creator/Coder)
                files = re.findall(r'##? ([\w\.-]+)\n', result.content)
                
                # Check for refusals or limitations
                refusal_keywords = ["cannot", "will not", "can't", "impossible", "security violation", "unable to", "lack api", "no api access", "terms of service"]
                is_refusal = any(kw.lower() in result.content.lower() for kw in refusal_keywords)
                
                if is_refusal:
                    console.print(Panel(Text(result.content), title=f"[bold red]⚠️ {next_agent} Alert[/bold red]", border_style="red", expand=True))
                else:
                    console.print(f"[bold blue]✓ {next_agent}[/bold blue]:")
                    if files:
                        for f in files[:5]: # Show first 5 files
                            console.print(f"  [yellow]➲[/yellow] [cyan]{f}[/cyan]")
                        if len(files) > 5:
                            console.print(f"  [dim]... and {len(files)-5} more files.[/dim]")
                    
                    # Show preview for all agents (including those that created files)
                    lines = result.content.strip().split("\n")
                    preview = "\n".join(lines[:10]) # Show first 10 lines
                    if len(lines) > 10 or len(result.content) > 1000:
                        preview += f"\n[dim]... (truncated, full log in Obsidian)[/dim]"
                    
                    # Use Text() to prevent MarkupError if model output contains brackets
                    console.print(Padding(Text(preview, style="italic"), (0, 4)))
                
                status.start()
                
            except Exception as e:
                console.print(f"[bold red]Error in loop:[/bold red] {e}")
                break

    # Finalization
    saved = orchestrator.save_workspace_files(state.history)
    log_path = orchestrator.log_session(state)
    
    console.print("\n[bold green]Session Complete![/bold green]")
    if saved:
        console.print(f"Files saved to ~/.jarvis/workspace: [blue]{', '.join([os.path.basename(f) for f in saved])}[/blue]")
    console.print(f"Session logged to: [blue]{log_path}[/blue]")

@app.command()
def list():
    """List available agents and their skills."""
    orchestrator = JarvisOrchestrator()
    orchestrator.discover_agents()
    
    table = Table(title="Available Jarvis Agents")
    table.add_column("Agent", style="cyan")
    table.add_column("Skill/Description", style="magenta")
    
    for name, info in orchestrator.agents.items():
        table.add_row(name, info['skill'])
    
    console.print(table)

@app.command()
def skills():
    """List available context skills that can be injected into agents."""
    orchestrator = JarvisOrchestrator()
    orchestrator.discover_skills()
    
    table = Table(title="Available Jarvis Skills")
    table.add_column("Skill", style="cyan")
    table.add_column("Description", style="magenta")
    
    for name, info in orchestrator.skills.items():
        table.add_row(name, info['description'])
    
    console.print(table)

if __name__ == "__main__":
    app()
