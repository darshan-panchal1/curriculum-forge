import asyncio
import json
import uuid
import requests
from typing import List, Optional

# --- Qdrant Imports ---
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct

# --- LangChain Imports ---
try:
    from langchain_huggingface import HuggingFaceEmbeddings
except ImportError:
    from langchain_community.embeddings import HuggingFaceEmbeddings

try:
    from langchain_qdrant import QdrantVectorStore
except ImportError:
    from langchain_community.vectorstores import Qdrant as QdrantVectorStore

from langchain_core.documents import Document
from src.config import settings

class StandardsDatabase:
    """
    Manages the ingestion and retrieval of educational standards using Qdrant.
    """
    
    def __init__(self):
        # 1. Initialize Qdrant Client (Sync)
        self.client = QdrantClient(
            host=settings.qdrant_host,
            port=settings.qdrant_port,
            check_compatibility=False  # Fixes version mismatch warning
        )
        self.collection_name = settings.qdrant_collection_name
        
        # 2. Initialize Embeddings
        self.embeddings = HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-MiniLM-L6-v2"
        )
        self.embedding_dim = 384
        
        # 3. Create Collection BEFORE initializing VectorStore Wrapper
        # This prevents the 404 error during VectorStore init
        self._initialize_collection()

        # 4. Initialize VectorStore Wrapper
        self.vector_store = QdrantVectorStore(
            client=self.client,
            collection_name=self.collection_name,
            embedding=self.embeddings,
        )

    def _initialize_collection(self):
        """Creates the Qdrant collection if it doesn't exist."""
        collections = self.client.get_collections().collections
        collection_names = [c.name for c in collections]
        
        if self.collection_name not in collection_names:
            print(f"Creating collection '{self.collection_name}'...")
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=VectorParams(
                    size=self.embedding_dim,
                    distance=Distance.COSINE
                )
            )
            print("Collection created.")
            # Trigger build if just created
            self._build_database()
        else:
            # Check if empty
            info = self.client.get_collection(self.collection_name)
            if info.points_count == 0:
                print("Collection exists but is empty. Building...")
                self._build_database()
            else:
                print(f"Collection '{self.collection_name}' is ready ({info.points_count} records).")

    def _fetch_and_clean_dataset(self) -> List[dict]:
        """Manually downloads and cleans the dataset schema."""
        url = "https://huggingface.co/datasets/allenai/achieve-the-core/resolve/main/standards.jsonl"
        print(f"Downloading dataset from {url}...")
        
        try:
            response = requests.get(url, stream=True)
            response.raise_for_status()
            
            data = []
            for line in response.iter_lines():
                if line:
                    item = json.loads(line)
                    conns = item.get('connections')
                    if conns:
                        if isinstance(conns, dict):
                            item['connections'] = [str(conns)] 
                        elif isinstance(conns, list):
                            item['connections'] = [str(c) for c in conns]
                    else:
                        item['connections'] = []
                    data.append(item)
            return data
        except Exception as e:
            print(f"Failed to download dataset: {e}")
            return []

    def _build_database(self):
        """Loads data and upserts to Qdrant."""
        dataset = self._fetch_and_clean_dataset()
        if not dataset: return

        points = []
        print(f"Processing {len(dataset)} standards...")
        
        for idx, row in enumerate(dataset):
            text_content = (
                f"Standard ID: {row.get('id', 'N/A')}\n"
                f"Level: {row.get('level', 'N/A')}\n"
                f"Description: {row.get('description', '')}"
            )
            
            payload = {
                "id": row.get('id'),
                "description": row.get('description'),
                "level": str(row.get('level', 'Unknown')),
                "cluster": str(row.get('cluster_type', 'None')),
                "source": "Common Core",
                "text_content": text_content,
                "connections": row.get('connections', [])
            }

            vector = self.embeddings.embed_query(text_content)
            
            points.append(PointStruct(
                id=str(uuid.uuid4()),
                vector=vector,
                payload=payload
            ))
            
            if len(points) >= 100:
                self.client.upsert(collection_name=self.collection_name, points=points)
                points = []
                print(f"Uploaded {idx + 1}...")
        
        if points:
            self.client.upsert(collection_name=self.collection_name, points=points)
        
        print(f"Database build complete.")

    async def query_standards(self, query_text: str, n_results: int = 3) -> List[Document]:
        """Performs semantic search using the LangChain VectorStore wrapper."""
        try:
            results = self.vector_store.similarity_search(
                query_text,
                k=n_results
            )
            return results
        except Exception as e:
            print(f"Error querying standards: {e}")
            import traceback
            traceback.print_exc()
            return []

    async def get_standard_by_id(self, std_id: str) -> Optional[Document]:
        """Retrieves a specific standard by ID using scroll."""
        try:
            results, _ = self.client.scroll(
                collection_name=self.collection_name,
                scroll_filter={
                    "must": [{"key": "id", "match": {"value": std_id}}]
                },
                limit=1
            )
            if results:
                p = results[0]
                return Document(
                    page_content=p.payload.get('text_content', ''),
                    metadata=p.payload
                )
            return None
        except Exception as e:
            print(f"Error retrieving ID: {e}")
            return None