import sys
from pathlib import Path
import os
import contextlib

# Silence HF/Sentence Transformers logs
os.environ["TOKENIZERS_PARALLELISM"] = "false"

import chromadb
from chromadb.utils import embedding_functions

# Add project root to sys.path to allow importing base_agent
sys.path.append(str(Path(__file__).resolve().parent.parent.parent))

try:
    from config import VAULT_ROOT, PROJECT_ROOT
except ImportError:
    VAULT_ROOT = os.path.expanduser("~/.jarvis/vault")
    PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agents.base_agent import BaseAgent, AgentInput, AgentOutput

# Configuration
VAULT_PATH = Path(VAULT_ROOT)
DB_PATH = Path(PROJECT_ROOT) / "db/chroma"

class LibrarianAgent(BaseAgent):
    def __init__(self):
        super().__init__(name="Librarian")
        # Initialize ChromaDB
        DB_PATH.mkdir(parents=True, exist_ok=True)
        self.chroma_client = chromadb.PersistentClient(path=str(DB_PATH))
        
        # Using a local embedding function (Sentence Transformers)
        with contextlib.redirect_stdout(open(os.devnull, 'w')):
            self.embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
                model_name="all-MiniLM-L6-v2"
            )
        
        self.collection = self.chroma_client.get_or_create_collection(
            name="jarvis_knowledge",
            embedding_function=self.embedding_fn
        )

    def _index_vault(self, limit=100):
        """Indexes new or updated files from the Obsidian vault."""
        print(f"[{self.name}] Scanning vault for new knowledge...")
        # Focus on indexing the agent data first as it's most relevant to Jarvis
        agent_data_path = VAULT_PATH / "Jarvis_Agent_Data"
        
        if not agent_data_path.exists():
            return

        indexed_count = 0
        for root, _, files in os.walk(agent_data_path):
            for file in files:
                if file.endswith(".md") and indexed_count < limit:
                    file_path = Path(root) / file
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            content = f.read()
                            if not content.strip(): continue
                            
                            # Use file path as ID to avoid duplicates
                            doc_id = str(file_path.relative_to(VAULT_PATH))
                            
                            self.collection.upsert(
                                documents=[content],
                                metadatas=[{"source": str(file_path), "filename": file}],
                                ids=[doc_id]
                            )
                            indexed_count += 1
                    except Exception as e:
                        print(f"Error indexing {file}: {e}")
        
        if indexed_count > 0:
            print(f"[{self.name}] Indexed {indexed_count} documents from vault.")

    def run(self, input_data: AgentInput) -> AgentOutput:
        print(f"[{self.name}] Searching semantic memory for: {input_data.task}")
        
        # 1. Update index (can be optimized to only run occasionally)
        self._index_vault(limit=50)
        
        # 2. Semantic Search
        results = self.collection.query(
            query_texts=[input_data.task],
            n_results=3
        )
        
        context_chunks = []
        if results['documents'] and results['documents'][0]:
            for i, doc in enumerate(results['documents'][0]):
                meta = results['metadatas'][0][i]
                context_chunks.append(f"--- Source: {meta['filename']} ---\n{doc}\n")
        
        knowledge_context = "\n".join(context_chunks) if context_chunks else "No relevant past knowledge found."
        
        # 3. Synthesize with LLM
        prompt = f"""
        You are the "Librarian" for Jarvis. Synthesize the following knowledge from the Obsidian vault for the current task.
        
        Current Task: {input_data.task}
        
        Retrieved Knowledge:
        {knowledge_context}
        
        Instructions:
        - Summarize the most relevant facts.
        - If no relevant info exists, just say "No relevant context found in vault."
        - Be concise.
        """
        
        response = self._call_llm(prompt, input_data.model)
        self._log_to_vault(response, input_data)
        
        if response.startswith("Error"):
            return AgentOutput(agent_name=self.name, content=self._clean_content(response), success=False, error=response)
            
        return AgentOutput(agent_name=self.name, content=self._clean_content(response))

def run(task, model="llama3.2:latest"):
    """Compatibility wrapper for the original orchestrator."""
    agent = LibrarianAgent()
    input_data = AgentInput(task=task, model=model)
    result = agent.run(input_data)
    return result.content

if __name__ == "__main__":
    # Test for the librarian agent
    print(run("What do my notes say about the Jarvis project?"))
