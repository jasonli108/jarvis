import sys
from pathlib import Path
import chromadb
from datetime import datetime
from typing import List, Dict, Any

# Add project root to sys.path
sys.path.append(str(Path(__file__).resolve().parent.parent.parent))

from agents.base_agent import BaseAgent, AgentInput, AgentOutput

class MemoryAgent(BaseAgent):
    """
    MemoryAgent: Inspired by claude-mem.
    Manages short-term and long-term memory via ChromaDB.
    Compresses history into 'Observations' and 'Summaries' to save tokens.
    """
    def __init__(self):
        super().__init__(name="Memory")
        try:
            from config import PROJECT_ROOT
            self.db_path = Path(PROJECT_ROOT) / "db" / "memory_store"
        except ImportError:
            self.db_path = Path(__file__).resolve().parent.parent.parent / "db" / "memory_store"
        self.db_path.mkdir(parents=True, exist_ok=True)
        self.client = chromadb.PersistentClient(path=str(self.db_path))
        self.collection = self.client.get_or_create_collection("observations")

    def store_observation(self, agent: str, task: str, result: str):
        """Stores a new technical observation."""
        timestamp = datetime.now().isoformat()
        obs_id = f"{agent}_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}"
        
        # We store the full result but also index a summary for retrieval
        # Increased limits to avoid losing crucial info like refusals
        self.collection.add(
            documents=[f"Agent {agent} performed task: {task}. Result: {result[:1000]}..."],
            metadatas=[{"agent": agent, "task": task, "timestamp": timestamp, "full_result": result[:5000]}],
            ids=[obs_id]
        )

    def get_compressed_context(self, query: str, limit: int = 5) -> str:
        """Retrieves and formats a compressed timeline of relevant past actions."""
        results = self.collection.query(
            query_texts=[query],
            n_results=limit
        )
        
        if not results['documents'] or not results['documents'][0]:
            return "No relevant past observations found."
            
        timeline = []
        # Sort by timestamp (in metadata) if possible, or just use relevance
        for i, doc in enumerate(results['documents'][0]):
            meta = results['metadatas'][0][i]
            timeline.append(f"[{meta['timestamp']}] {meta['agent']}: {meta['task']} -> {doc}")
            
        return "\n".join(timeline)

    def run(self, input_data: AgentInput) -> AgentOutput:
        mode = input_data.context.get("mode", "retrieve")
        
        if mode == "store":
            self.store_observation(
                input_data.context.get("agent", "unknown"),
                input_data.context.get("task", ""),
                input_data.content # We use content field for the result to store
            )
            return AgentOutput(agent_name=self.name, content="Observation stored.")
            
        # Default: retrieve compressed context
        context = self.get_compressed_context(input_data.task)
        return AgentOutput(agent_name=self.name, content=context)

def run(task, model="llama3.2:latest"):
    agent = MemoryAgent()
    input_data = AgentInput(task=task, model=model)
    return agent.run(input_data).content
